"""The window's shell in the look the user chose on 22 December 2026 ("Ink"): a side list of four tabs
(Home, Assignments, Workflow, Settings) and nothing else, the pages that left it still there under the tab
each is reached from, Home leading with what needs the user, and Settings saying where Noir reads and what
does the work.

The real app.js and pages.js are played with Node by workspace_shell.js, with every page script the window
loads, on listings the engine's own Connections and Plans made and on the real Runtime's events for one run.
Where Node isn't installed those tests are skipped, and the ones that read the files still run."""

import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from concierge import plans
from concierge.connections import Connections
from concierge.ui import workspace
from tests.test_connections import BASE
from tests.test_plans import Apps
from tests.test_workspace_states import finished

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_shell.js")
WEB = workspace.PAGES
TABS = ["Home", "Assignments", "Workflow", "Workspace", "Settings"]
# Settings' own pages, as words across its top with Settings first (the user, 22 December 2026: "the advanced part is so hard to
# see. Make those buttons next to settings. So like on top theres Settings / Agents / History / Connections").
ACROSS = [("Settings", "settings"), ("Agents", "agents"), ("Skills", "skills"), ("History", "activity"), ("Connections", "connections")]
# The pages that are no tab and no word of that row, each with the tab that stays lit while it is open and what its way back says.
UNDER = {"space": ("Workspace", "Workspace"), "workflows": ("Workspace", "Workspace")}


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    tmp = tmp_path_factory.mktemp("shell")
    # What the page is told is the engine's own: a practice run's listing before anything is connected, and with its calendar link.
    here = Connections(practice=True, now=lambda: datetime.now().astimezone())
    before = here.listing()
    due = here.connect("canvas", "feed", {"link": f"{BASE}/feeds/calendars/user_x.ics"})["listing"]
    # A place that wants its sign-in again, as a listing says it: on the place's own state, and on it as a source of what is due.
    out = json.loads(json.dumps(due))
    next(one for one in out["connections"] if one["key"] == "canvas")["state"].update(error="Canvas wants you to sign in again.", out=True)
    out["due"]["sources"][0].update(error="Canvas wants you to sign in again.", out=True)
    off = plans.Plans(Apps(), tmp / "off.json").listing()
    everywhere = ["home", "coursework", "operations", "spaces", *[route for _, route in ACROSS], *UNDER]
    # A practice run's Canvas by its token, which tells where the user stands in each course; the calendar link tells none.
    stands = Connections(practice=True, now=lambda: datetime.now().astimezone()).connect("canvas", "token", {"address": "canvas.school.test", "token": "made-up"})["listing"]
    scenes = {
        "new": {"listing": before, "plans": off, "visit": everywhere, "keys": True,
                "press": [["home", "Connect your school"], ["settings", "Connect your school"], *[["settings", label] for label, _ in ACROSS], ["connections", "Agents"],
                          ["space", "Workspace"], ["agents", "Home"], ["home", "Workspace"]]},
        "due": {"listing": due, "plans": off, "visit": ["home", "settings", "coursework"]},
        "stands": {"listing": stands, "plans": off, "visit": ["home"]},
        "needs": {"listing": due, "plans": off, "events": finished(), "visit": ["home", "review"], "press": [["home", "Review"], ["review", "Workflow"]]},
        "out": {"listing": out, "plans": off, "events": finished(), "visit": ["home", "settings"]},
        "off": {"listing": before, "plans": off, "kept": False, "runtime": {"connected": False, "why": "Ollama isn't running.", "model": ""}, "visit": ["home", "operations", "settings"]},
        "preview": {"preview": True, "visit": ["home", "settings"]},
        "deep": {"listing": before, "plans": off, "hash": "#/skills"},
        "asking": {"listing": None, "plans": None, "visit": ["home", "settings"]},  # the app's side has not answered yet
    }
    question = tmp / "asked-shell.json"
    question.write_text(json.dumps({"scenes": scenes}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(question)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    told = json.loads(done.stdout)
    for name, scene in told.items():  # no screen threw as it was drawn, and no press found its button gone
        for to, seen in scene["visits"].items():
            assert "threw" not in seen, (name, to, seen["threw"])
        for seen in scene["presses"]:
            assert "threw" not in seen, (name, seen["from"], seen["label"], seen["threw"])
    return told


def test_the_side_list_is_five_tabs_and_nothing_else(played):
    opened = played["new"]["opened"]
    # The user's decision of 22 December 2026: "Home, Assignments, Workflow, Settings seems better."; and later that day, shown the
    # window: "Workspace should come out of there and be on the side tab."
    assert opened["tabs"] == TABS
    assert opened["side"] == "Noir" + "".join(TABS)  # no agents, no Spaces by name, no counts, and nothing at the foot while all is well
    assert opened["icons"] == ["home", "coursework", "workflows", "spaces", "settings"]
    assert opened["foot"] == []


def test_the_window_opens_on_home_whatever_the_workspace_holds(played):
    # It used to open on Operations, or on Home only while the introduction was still to be seen.
    for name in ("new", "due", "off", "preview"):
        opened = played[name]["opened"]
        assert opened["route"] == "home" and opened["hash"] == "#/home" and opened["lit"] == ["Home"] and opened["page"] == "page home", name
    # An address that names a screen opens on it.
    assert played["deep"]["opened"]["route"] == "skills" and played["deep"]["opened"]["title"] == "Skills"


def test_each_tab_draws_its_own_screen_and_lights_itself(played):
    seen = played["new"]["visits"]
    for route, tab, title in (("home", "Home", "Nothing needs you."), ("coursework", "Assignments", "Assignments"), ("operations", "Workflow", "Workflow"), ("spaces", "Workspace", "Workspace")):
        assert seen[route]["lit"] == [tab] and seen[route]["title"] == title and seen[route]["page"] == f"page {route}", route
        assert seen[route]["back"] == ""  # a tab is nobody's page: it has no way back
        assert seen[route]["tabs"] == TABS
        assert seen[route]["across"] == []  # the row of words is Settings' own


def test_a_page_that_is_no_tab_is_under_one_with_the_way_back(played):
    seen = played["new"]["visits"]
    for route, (tab, back) in UNDER.items():
        assert seen[route]["lit"] == [tab], route
        assert seen[route]["back"] == back, route
        assert seen[route]["title"], route  # it drew, with its own heading
        assert seen[route]["tabs"] == TABS
    after = {(one["from"], one["label"]): one["route"] for one in played["new"]["presses"]}
    assert after[("space", "Workspace")] == "spaces"  # a Space that is no course's goes back to the list of Spaces
    assert after[("agents", "Home")] == "home" and after[("home", "Workspace")] == "spaces"  # the tabs work from any page


def test_settings_own_pages_are_words_across_its_top_and_the_open_one_is_lit(played):
    seen = played["new"]["visits"]
    labels = [label for label, _ in ACROSS]
    for label, route in ACROSS:
        at = seen[route]
        assert at["lit"] == ["Settings"], route  # the tab in the side list stays lit on every one of them
        assert at["across"] == labels and at["open"] == [label], route
        assert at["back"] == "", route  # the row is the way between them: no way back is drawn
        assert at["page"].startswith(f"page {route}") and "tabbed" in at["page"], route
        assert at["advanced"] == "", route  # the line of links at the foot, which was "so hard to see", is gone
    after = {(one["from"], one["label"]): one["route"] for one in played["new"]["presses"]}
    for label, route in ACROSS:
        assert after[("settings", label)] == route, label
    assert after[("connections", "Agents")] == "agents"  # and from one of them to another
    assert "Workflows" not in seen["settings"]["words"] and "Advanced" not in seen["settings"]["words"]  # the old empty page is not offered


def test_a_review_is_under_workflow_and_leads_back_to_it(played):
    needs = played["needs"]
    review = needs["visits"]["review"]
    assert review["route"] == f"review/{needs['task']}" and review["lit"] == ["Workflow"] and review["back"] == "Workflow"
    after = {(one["from"], one["label"]): one["route"] for one in needs["presses"]}
    assert after[("review", "Workflow")] == "operations"


def test_home_says_first_what_needs_the_user(played):
    new, needs, out = played["new"]["visits"]["home"], played["needs"]["visits"]["home"], played["out"]["visits"]["home"]
    assert new["say"].startswith("Nothing needs you.") and new["needs"] == [] and new["needsHead"] == ""
    # A finished result waits for review: it is counted, listed, and its Review is right there.
    assert needs["say"].startswith("1 thing needs you.") and needs["needsHead"] == "Needs you1"
    assert len(needs["needs"]) == 1 and needs["needs"][0].endswith("Review") and "Writer" in needs["needs"][0]
    after = {(one["from"], one["label"]): one["route"] for one in played["needs"]["presses"]}
    assert after[("home", "Review")] == f"review/{played['needs']['task']}"
    # A place that wants its sign-in again needs the user too. Its own line, with its button, is in the Due panel under the headline.
    assert out["say"].startswith("2 things need you.") and out["needsHead"] == "Needs you1"
    assert "Canvas wants you to sign in again." in out["words"] and "Sign in again" in out["buttons"]


def test_home_says_the_week_once_and_shows_what_is_due(played):
    due = played["due"]["visits"]["home"]
    # The week's first line is the headline's second half, in code's words (due.summary), and the rest of it is the paragraph under it.
    said = re.fullmatch(r"Nothing needs you\.(This week: .+)\.", due["say"])
    assert said, due["say"]
    assert due["panel"] and due["first"] == ""
    assert due["words"].count(said.group(1)) == 1  # said once: the panel under it is only the list
    assert due["week"] and due["words"].count(due["week"]) == 1
    assert "due-summary" not in (WEB / "noir.css").read_text(encoding="utf-8") and "due-tile" not in (WEB / "connections.js").read_text(encoding="utf-8")
    assert re.fullmatch(r"\w+day \d{1,2} \w+", due["day"])


def test_home_says_where_the_user_stands_only_as_a_place_tells_it(played):
    # The user, 22 December 2026: "I want to see my standing grade". A practice run's Canvas by its token tells one for each course.
    stands = played["stands"]["visits"]["home"]
    assert stands["stand"][:3] == ["BIO 20191.4%A-", "ENGL 11088.0%B+", "MATH 24093.5%A"]
    assert len(stands["fine"]) == 1 and re.fullmatch(r"by each course's own sum \u00b7 from Canvas \d\d:\d\d", stands["fine"][0])  # and no line says it can't tell
    assert "Where you stand" in stands["words"]
    # The calendar link tells no grade, and Home says so in a line rather than drawing an empty table.
    link = played["due"]["visits"]["home"]
    assert link["stand"] == [] and link["fine"] == ["Canvas's calendar link doesn't tell Noir your grade in a course.", "Read in Noir's own browser, after you sign in once, Canvas shows Noir your grade in each course, every assignment and what each one asks."]
    # With nothing connected there is no side at all.
    new = played["new"]["visits"]["home"]
    assert new["stand"] == [] and new["fine"] == [] and "Where you stand" not in new["words"]


def test_with_nothing_connected_home_has_one_thing_to_do_first(played):
    new = played["new"]["visits"]["home"]
    assert new["first"].startswith("Start with your school") and not new["panel"]
    assert new["say"] == "Nothing needs you."  # no week to speak of
    after = {(one["from"], one["label"]): one["route"] for one in played["new"]["presses"]}
    assert after[("home", "Connect your school")] == "connections" and after[("settings", "Connect your school")] == "connections"
    # A window with no app side behind it (a preview in a browser) says the same.
    assert played["preview"]["visits"]["home"]["first"].startswith("Start with your school")
    # Until the app's side has said what is connected, nothing is said either way: the card would flash at every start otherwise.
    asking = played["asking"]["visits"]
    assert asking["home"]["first"] == "" and not asking["home"]["panel"] and asking["home"]["say"] == "Reading what is due\u2026"  # nor that nothing needs them
    assert "Asking what is connected" in asking["settings"]["sets"][0] and "Your plansAsking" in asking["settings"]["sets"][1]


def test_home_draws_nothing_it_has_no_work_behind(played):
    for name in ("new", "due", "needs"):
        home = played[name]["visits"]["home"]
        # No box to ask Noir "anything" yet, no share of the grade, no tokens saved: the chosen still shows them, and nothing is built behind them.
        for words in ("Ask Noir", "% of your grade", "tokens", "My Spaces", "Recent activity", "Meet Writer", "Hand it in"):
            assert words not in home["words"], (name, words)
    assert played["new"]["visits"]["home"]["working"] == ""  # nothing is said to be worked on while nothing is


def test_settings_says_where_noir_reads_and_what_does_the_work(played):
    new, due, out = played["new"]["visits"]["settings"], played["due"]["visits"]["settings"], played["out"]["visits"]["settings"]
    school, work, kept = new["sets"]
    assert school.startswith("Your schoolNothing is connected yet") and "Noir only reads there. It never hands anything in: you press Submit yourself." in school
    assert due["sets"][0].startswith("Your schoolNoir reads 1 place for you.") and "Canvas" in due["sets"][0]
    assert "Canvas: needs your sign-in" in out["sets"][0]
    # What writes: the built-in model, the plans in use (none: a plan is off until it is switched on), and each agent's own setting.
    assert work.startswith("The AI that does the workOn this computerthe built-in modelYour plansNone in use")
    for agent in ("Writer", "Research Analyst", "Web Scout"):
        assert f"{agent}On this computer" in work
    assert kept.startswith("Kept on this computer") and "Delete everything" in kept
    # What the chosen still draws and nothing is built behind is not drawn: how you write, how much Noir does, the background.
    for words in ("How you write", "How much Noir does", "In the background", "Ctrl K", "Show the introduction again"):
        assert words not in new["words"], words


def test_the_foot_of_the_side_list_speaks_only_when_something_is_off(played):
    assert played["due"]["opened"]["foot"] == []
    assert played["off"]["opened"]["foot"] == ["Tasks can't be started", "Practice run: nothing is kept"]
    assert played["preview"]["opened"]["foot"] == ["Tasks can't be started", "Preview: nothing is kept"]
    # Workflow, where tasks are started, says why in the engine's words; Settings too.
    assert "Ollama isn't running." in played["off"]["visits"]["operations"]["words"]
    assert "Not connected. Ollama isn't running." in played["off"]["visits"]["settings"]["words"]


def test_ctrl_k_is_gone_with_the_pages_it_listed_and_ctrl_j_still_gives_work(played):
    keys = played["new"]["keys"]
    assert keys["k"]["taken"] is False and keys["k"]["command"] is False and keys["k"]["brief"] is False and keys["k"]["route"] == "home"
    assert keys["j"]["taken"] is True and keys["j"]["brief"] is True


def test_the_page_has_no_top_bar_and_the_look_is_shipped_with_it():
    index = (WEB / "index.html").read_text(encoding="utf-8")
    app = (WEB / "app.js").read_text(encoding="utf-8")
    css = (WEB / "noir.css").read_text(encoding="utf-8")
    assert 'id="top"' not in index and '$("top")' not in app and "#top" not in css and "var(--top)" not in css
    assert "side-agent" not in app and "side-agent" not in css and "command.open" not in app
    # The serif is beside the page, so the headline is drawn with no internet; lilac is the one colour for what needs the user.
    for name in ("InstrumentSerif-Regular.woff2", "InstrumentSerif-Italic.woff2", "OFL.txt"):
        assert (WEB / "fonts" / name).is_file(), name
    assert 'url("fonts/InstrumentSerif-Regular.woff2")' in css and workspace.missing() == []
    assert "--attention: #cdb2de;" in css and "--bg: #0e0e10;" in css and '--serif: "Instrument Serif"' in css
    assert "213, 167, 93" not in css and "#D5A75D" not in css  # the amber it took the place of is gone
    # A narrow window folds the list to its four icons; nothing else was in it to lose.
    assert "@media (max-width: 940px)" in css and ".nav-item > span, .side-foot span:last-child { display: none; }" in css
