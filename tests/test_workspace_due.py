"""What is due, in the window: the dates are sums in code on what a connection read, the
Connections page is drawn from a connection's own declaration, a secret that is typed goes
to the app's side once and is never drawn or kept by the page, and nothing of a connection
is in the workspace's saved file.

The page's scripts are played with Node by workspace_due.js on listings the engine's own
Connections made in a practice run; where Node isn't installed those tests are skipped, and
the ones about the app's side still run."""

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from concierge.connections import CATALOG, PRACTICE, Connections, MemoryKeys, connections_path
from concierge.connections.shape import DONE, EXCUSED, HANDED_IN, MISSING, NOT_HANDED_IN, SECRET
from concierge.ui import workspace
from concierge.ui.workspace import background
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_connections import BASE, NOW, TOKEN, School

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_due.js")
WEB = workspace.PAGES
CANVAS = CATALOG["canvas"]
TOKEN_WAY, FEED_WAY = CANVAS.way("token"), CANVAS.way("feed")
OVERDUE = ["Old essay", "Lab report 3", "Missed this morning"]
TODAY = ["Morning quiz", "Morning lecture", "Problem set 9", "Open house today"]
WEEK = ["Quiz 6", "Reading response", "Lab safety day", "Field trip form", "Bring calculator", "Essay draft"]
LATER = ["Final project", "Classes start"]
EVENTS = {"Morning lecture", "Open house today", "Lab safety day", "Classes start"}  # calendar events: listed, folded, never to do
without_events = lambda names: [name for name in names if name not in EVENTS]  # noqa: E731
# A course's list as a browser might copy it from Gradescope's page, made up: one thing the calendar lists that day too,
# one it lists on another day, one only here, and one with no date.
PASTE = ("Name\tStatus\tReleased\tDue (PST)\n"
         "Quiz 6\tNo Submission\tDec 15 at 9:00AM\tDec 22 at 5:00PM\n"
         "Lab report 3\tSubmitted\tDec 10 at 12:00AM\tDec 23 at 11:59PM\n"
         "Problem set 5\tNo Submission\tDec 15 at 9:00AM\tDec 24 at 5:00PM\n"
         "Lab report 4\tNo Submission\n")
READS_AT = "14:10"  # the stand-in clock in workspace_due.js


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    # What a page is told is the engine's own: a practice run's listings, before and after connecting each way.
    here = Connections(practice=True, now=lambda: datetime(2026, 12, 19, 22, 10, tzinfo=timezone.utc))
    told = {"before": here.listing()}
    told["token"] = here.connect("canvas", "token", {"address": "canvas.school.test", "token": TOKEN})["listing"]
    told["feed"] = here.connect("canvas", "feed", {"link": f"{BASE}/feeds/calendars/user_x.ics"})["listing"]
    # When each was read is set to the stand-in clock's own moment, on this computer's clock, so the page's words are the same in any time zone.
    read = datetime(2026, 12, 19, 14, 10).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for listing in (told["token"], told["feed"]):
        listing["connections"][0]["state"]["checked"] = listing["due"]["sources"][0]["checked"] = read
    # Step 5's: a calendar link with a class that meets six times, then a list pasted for one of its courses, the class hidden from
    # Home, and one thing ticked. Made at the page's own moment on this computer's clock, so the days come out the same anywhere.
    local = datetime(2026, 12, 19, 14, 10).astimezone()
    five = Connections(practice=True, now=lambda: local)
    told["calendar"] = five.connect("canvas", "feed", {"link": f"{BASE}/feeds/calendars/user_x.ics"})["listing"]
    told["hidden"] = five.series("canvas", "BIO 201", "Lecture", "hide")["listing"]
    told["shown"] = five.series("canvas", "BIO 201", "Lecture", "show")["listing"]
    told["preview"] = five.paste("gradescope", "BIO 201", PASTE, "canvas")
    told["pastedChars"] = len(PASTE)
    told["pasted"] = five.paste("gradescope", "BIO 201", PASTE, "canvas", keep=True)["listing"]
    first = next(one for one in told["pasted"]["due"]["items"] if one["title"] == "Problem set 9")
    told["ticked"] = five.mark(first["id"], True)["listing"]
    # Two rows of one name: the calendar has Quiz 6 at 14:00 on the 22nd, and a list pasted for its course says the 23rd.
    twins = Connections(practice=True, now=lambda: local)
    twins.connect("canvas", "feed", {"link": f"{BASE}/feeds/calendars/user_x.ics"})
    told["twins"] = twins.paste("gradescope", "BIO 201", "Quiz 6\tDec 23 at 5:00PM", "canvas", keep=True)["listing"]
    # The review's: lists pasted for a course the calendar names and for one it doesn't, one of the second ticked though the paste
    # said it wasn't handed in; and a pasted list alone, everything on it past and handed in.
    two = Connections(practice=True, now=lambda: local)
    two.connect("canvas", "feed", {"link": f"{BASE}/feeds/calendars/user_x.ics"})
    two.paste("gradescope", "MATH 240", "Problem set 10\tNo Submission\tDec 15\tDec 22 at 5:00PM", "canvas", keep=True)
    two.paste("gradescope", "CHEM 101", "Stoich worksheet\tNo Submission\tDec 15\tDec 22 at 5:00PM\nTitration lab\tNo Submission\tDec 15\tDec 23 at 5:00PM", keep=True)
    lab = next(one for one in two.listing()["due"]["items"] if one["title"] == "Titration lab")
    told["two"] = two.mark(lab["id"], True)["listing"]
    alone = Connections(practice=True, now=lambda: local)
    told["pastedOnly"] = alone.paste("gradescope", "CHEM 101", "Stoich worksheet\tSubmitted\tDec 1\tDec 10 at 5:00PM\nTitration lab\tSubmitted\tDec 1\tDec 12 at 5:00PM", keep=True)["listing"]
    # The second review's: a course whose every thing the calendar lists that day too; the preview of a list pasted again; lists
    # pasted at two times of day; and a preview with one thing too long past.
    joined = Connections(practice=True, now=lambda: local)
    feed = joined.connect("canvas", "feed", {"link": f"{BASE}/feeds/calendars/user_x.ics"})["listing"]
    engl = [one for one in feed["due"]["items"] if one["course"] == "ENGL 110" and one["kind"] != "event"]
    written = lambda one: f"{(at := datetime.fromisoformat(one['due'].replace('Z', '+00:00')).astimezone()):%b} {at.day} at {at:%I:%M%p}"  # noqa: E731
    told["joined"] = joined.paste("gradescope", "ENGL 110", "\n".join(f"{one['title']}\tNo Submission\tDec 1\t{written(one)}" for one in engl), "canvas", keep=True)["listing"]
    assert all(one.get("merged") for one in told["joined"]["due"]["items"] if one["course"] == "ENGL 110" and one["kind"] != "event")
    told["replacing"] = five.paste("gradescope", "BIO 201", PASTE, "canvas")
    clock = [local.replace(hour=10, minute=0)]
    times = Connections(practice=True, now=lambda: clock[0])
    times.paste("gradescope", "CHEM 101", "Stoich worksheet\tNo Submission\tDec 15\tDec 22 at 5:00PM", keep=True)
    clock[0] = local.replace(hour=14, minute=0)
    told["times"] = times.paste("gradescope", "MATH 240", "Problem set 10\tNo Submission\tDec 15\tDec 23 at 5:00PM", keep=True)["listing"]
    told["removed"] = times.unpaste("gradescope", "MATH 240")  # the newest list removed: Home's time is the one left's
    # A list joined to the calendar's course, and the calendar then disconnected.
    joined = Connections(practice=True, now=lambda: local)
    joined.connect("canvas", "token", {"address": "canvas.school.test", "token": "made-up"})
    joined.paste("gradescope", "BIO 201", "Problem set 5\tNo Submission\tDec 15\tDec 23 at 5:00PM", "canvas", keep=True)
    told["gone"] = joined.disconnect("canvas")
    told["previewOld"] = Connections(practice=True, now=lambda: local).paste("gradescope", "BIO 201", "Homework 0\tNo Submission\tAug 25\tSep 1 at 11:59PM\nQuiz 6\tNo Submission\tDec 15\tDec 22 at 5:00PM")
    for listing in (told["calendar"], told["hidden"], told["shown"], told["pasted"], told["ticked"], told["twins"], told["two"], told["pastedOnly"], told["joined"]):
        for source in listing["due"]["sources"]:
            if not source["pasted"]:
                source["checked"] = read
    path = tmp_path_factory.mktemp("due") / "told.json"
    path.write_text(json.dumps(told), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(path)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def titles(panel):
    return {group["label"]: [row["title"] for row in group["rows"]] for group in panel["groups"]}


def rows(panel):
    return {row["title"]: row for group in panel["groups"] for row in group["rows"]}


# ---------------------------------------------------------------- the sums


def test_code_sorts_what_is_due_into_overdue_today_the_week_and_later(played):
    now = played["sums"]["now"]
    assert now == {"overdue": OVERDUE, "today": TODAY, "week": WEEK, "later": LATER, "todo": 6}
    # Left out: a date that passed on an earlier day with nothing owed, and a date nobody can read.
    listed = set(OVERDUE + TODAY + WEEK + LATER)
    assert not listed & {"Yesterday's review session", "Handed in yesterday", "No date that can be read"}
    assert played["sums"]["nothing"] == [[0, 0], [0, 0]] and played["sums"]["week"] == 7


def test_overdue_is_only_what_the_place_says_was_owed_and_to_do_leaves_out_what_is_settled(played):
    said = played["sums"]["said"]
    assert all(said[name][1]["key"] == "need" for name in OVERDUE)  # amber is for these alone
    # Passed today with nothing owed: still on today's list, and no longer counted.
    assert said["Morning quiz"] == ["was 09:00", {"words": "Handed in", "key": "ok"}] and said["Morning lecture"] == ["was 10:00", None]
    # 6 to do: the three overdue, and what is still to come in seven days to hand in and not handed in, excused or ticked off.
    # A calendar event ("Open house today", "Lab safety day") is listed, and nothing to hand in.
    todo = OVERDUE + ["Problem set 9", "Quiz 6", "Essay draft"]
    assert len(todo) == played["sums"]["now"]["todo"]
    assert {name for name in TODAY + WEEK if said[name][1] and said[name][1]["key"] == "ok"} == {"Morning quiz", "Reading response", "Field trip form", "Bring calculator"}


def test_when_a_thing_is_due_is_said_in_as_few_words_as_say_it(played):
    said = {name: told[0] for name, told in played["sums"]["said"].items()}
    assert said == {
        "Old essay": "was due 10 Dec", "Lab report 3": "was due Thu 23:59", "Missed this morning": "was due 08:00",
        "Morning quiz": "was 09:00", "Morning lecture": "was 10:00", "Problem set 9": "23:59", "Open house today": "today",
        "Quiz 6": "tomorrow 14:00", "Reading response": "Mon 17:00", "Lab safety day": "Tue", "Field trip form": "Wed 12:00", "Bring calculator": "Thu",
        "Essay draft": "Sat 26 Dec, 23:59",  # a week on has today's own name, so it is said with its date
        "Final project": "Sun 27 Dec, 12:00", "Classes start": "Mon 4 Jan"}
    tags = {name: told[1] and told[1]["words"] for name, told in played["sums"]["said"].items()}
    assert {tags["Lab report 3"], tags["Old essay"], tags["Morning quiz"], tags["Field trip form"], tags["Bring calculator"], tags["Lab safety day"]} == {
        "Missing", "Not handed in", "Handed in", "Excused", "Done", None}
    assert played["sums"]["read"] == {"today": "13:05", "yesterday": "yesterday 22:00", "earlier": "Tue 15 Dec", "never": "", "nonsense": ""}


def test_after_midnight_what_was_due_last_night_is_overdue_with_nothing_read_again(played):
    after = played["sums"]["afterMidnight"]
    assert after["overdue"] == OVERDUE + ["Problem set 9"] and after["today"] == ["Quiz 6"]
    assert after["week"] == ["Reading response", "Lab safety day", "Field trip form", "Bring calculator", "Essay draft", "Final project"] and after["later"] == ["Classes start"]
    said = played["sums"]["saidAfterMidnight"]
    assert said["Problem set 9"] == ["was due Sat 23:59", {"words": "Not handed in", "key": "need"}] and said["Quiz 6"][0] == "14:00" and said["Reading response"][0] == "tomorrow 17:00"
    assert "Morning quiz" not in said and "Open house today" not in said  # yesterday's, with nothing owed
    # The window, drawn again after midnight from the same listing.
    drawn = played["reopened"]["afterMidnight"]
    assert titles(drawn["panel"])["Overdue"] == OVERDUE + ["Problem set 9"] and drawn["panel"]["source"] == f"Canvas · read yesterday {READS_AT}"


def test_the_words_for_where_a_thing_stands_are_the_ones_a_connection_gives():
    text = (WEB / "due.js").read_text(encoding="utf-8")
    assert set(re.findall(r'(\w+): "[A-Z][a-z ]+"', re.search(r"const WORDS = \{(.*?)\};", text).group(1))) == {HANDED_IN, EXCUSED, DONE, MISSING, NOT_HANDED_IN}
    assert f'const SETTLED = ["{HANDED_IN}", "{EXCUSED}", "{DONE}"];' in text and f'const OWED = ["{MISSING}", "{NOT_HANDED_IN}"];' in text


# ---------------------------------------------------------------- the Connections page


def test_with_nothing_connected_the_page_offers_each_place_and_nothing_is_said_to_be_due(played):
    told = played["nothingConnected"]
    assert told["first"] == {"title": "Connections", "notices": ["Looking at what is connected…"], "cards": []}
    reached = [place for place in CATALOG.values() if not place.pastes and place.key != "websites"]  # courses' own websites have a card once one is allowed (tests/test_workspace_sites.py)
    assert told["page"]["cards"][:2] == [{"name": place.name, "status": ["status off", "Not connected"], "facts": [["Leaves this computer", place.leaves]],
                                          "quiet": [["part-quiet", place.about]], "buttons": [[f"Connect {place.name}", "on"]]} for place in reached]
    # A place with a pasted way and another beside it offers each, with what it does and what to weigh: the choice is the user's.
    pasted = CATALOG["gradescope"]
    check, paste = pasted.way("check"), pasted.way("paste")
    assert told["page"]["cards"][2] == {"name": "Gradescope", "status": ["status off", "Not connected"], "facts": [["Leaves this computer", pasted.leaves]],
                                        "quiet": [["part-quiet", pasted.about], ["part-quiet", check.about], ["part-quiet", check.note], ["part-quiet", paste.about], ["part-quiet", paste.note]],
                                        "buttons": [["Sign in to Gradescope", "on"], ["Paste a course's list", "on"]]}
    assert told["page"]["notices"] == [PRACTICE]
    assert told["panel"] is None and told["count"] is None and told["later"] == [None, None]
    assert told["calls"] == [["connections"]]  # asked once, and nothing is read from a place that isn't connected


def test_the_form_is_the_connections_own_declaration(played):
    form = played["connecting"]["form"]
    assert form["title"] == "Connect Canvas" and form["actions"] == [["Cancel", ""], ["Connect", "primary"]]
    assert form["ways"] == [[way.key, way.label, way.about] for way in CANVAS.ways] and form["way"] == "token"
    # The form opens on the place's first way in, the one that asks least of the user (a browser of Noir's own, signed in to once).
    # That way says what it is on a sheet of its own first, where its address is asked too: here it has no box, and the button leads on.
    first = played["connecting"]["first"]
    assert first["way"] == CANVAS.ways[0].key == "own" and CANVAS.ways[0].consent and first["fields"] == []
    assert first["actions"] == [["Cancel", ""], ["Continue", "primary"]]
    assert first["facts"] == [["Noir reads", CANVAS.ways[0].reads], ["Leaves this computer", CANVAS.leaves]] and first["quiet"] == [["part-quiet", CANVAS.ways[0].note]]
    for drawn, way in ((form, TOKEN_WAY), (played["connecting"]["feedForm"], FEED_WAY), (played["connecting"]["backForm"], TOKEN_WAY)):
        assert [(field["label"], field["hint"], field["placeholder"]) for field in drawn["fields"]] == [(setting.label, setting.where, setting.placeholder) for setting in way.settings]
        # A secret is typed into a box that hides it and that the browser is told not to remember.
        assert [(field["type"], field["autocomplete"]) for field in drawn["fields"]] == [("password", "off") if setting.kind == SECRET else ("text", "") for setting in way.settings]
        assert drawn["facts"] == [["Noir reads", way.reads], ["Leaves this computer", CANVAS.leaves]] and drawn["quiet"] == [["part-quiet", way.note]]
        assert all(field["value"] == "" for field in drawn["fields"])


def test_a_refusal_is_said_in_the_form_which_stays_open(played):
    refused = played["connecting"]["refused"]
    assert refused["closes"] is False and refused["toasts"] == [] and refused["page"] == ["status off", "Not connected"]
    assert refused["form"]["quiet"][-1] == ["part-quiet bad", "Canvas didn't accept that token."]
    assert [field["value"] for field in refused["form"]["fields"]] == ["canvas.school.test", TOKEN]  # still there to be put right


def test_what_was_typed_goes_to_the_apps_side_once_and_the_secret_is_never_drawn_or_held(played):
    told = played["connecting"]
    assert told["calls"] == [["connections"]] + [["connect", "canvas", "token", {"address": "canvas.school.test", "token": TOKEN}]] * 2
    assert told["accepted"] == {"closes": True, "toasts": ["Canvas is connected: 3 courses."], "drewAgain": True}
    assert told["secretSeen"] is False
    card = told["page"]["cards"][0]
    assert card["status"] == ["status go", "Connected"] and card["buttons"] == [["Read again", "on"], ["Change", "on"], ["Disconnect", "on"]]
    assert card["facts"] == [["Connected by", "Access token · canvas.school.test"], ["Noir reads", TOKEN_WAY.reads], ["Leaves this computer", CANVAS.leaves],
                             ["Last read", f"{READS_AT} · 6 things with a date"], ["For a task", "Instructions: add them with “From Canvas” when you give an agent work."]]
    # Changing it: the address is filled in, the token box is empty.
    assert [(field["label"], field["value"]) for field in told["change"]["fields"]] == [("Your school's Canvas address", "canvas.school.test"), ("Access token", "")]


# ---------------------------------------------------------------- the Due panel


def test_home_lists_what_is_due_by_when_with_where_each_stands(played):
    panel = played["connecting"]["panel"]
    assert panel["title"] == "Due" and panel["badge"] == "6 to do" and panel["source"] == f"Canvas · read {READS_AT}"
    # Calendar events are folded into one line under each section, and unfolded by it.
    assert titles(panel) == {"Overdue": OVERDUE, "Today": without_events(TODAY), "Next 7 days": without_events(WEEK)} and panel["more"] == "and 2 more after that"
    assert [group["fold"] for group in panel["groups"]] == ["", "2 calendar events", "1 calendar event"]
    drawn = rows(panel)
    assert drawn["Lab report 3"] == {"title": "Lab report 3", "tag": ["due-tag need", "Missing"], "from": "", "sub": "BIO 201 · was due Thu 23:59", "done": False, "tick": None, "buttons": ["Start on it", "Open", "Ignore"]}
    assert drawn["Problem set 9"] == {"title": "Problem set 9", "tag": ["due-tag", "Not handed in"], "from": "", "sub": "MATH 240 · 23:59", "done": False, "tick": None, "buttons": ["Start on it", "Open", "Ignore"]}
    assert drawn["Reading response"]["tag"] == ["due-tag ok", "Handed in"] and drawn["Reading response"]["done"] is True
    assert {name for name, row in drawn.items() if row["tag"] and row["tag"][0] == "due-tag need"} == set(OVERDUE)
    # The summary: how much is to hand in this week and when, what is overdue, in code's words.
    assert panel["summary"] == ["This week: 3 to hand in, 3 overdue",
                                "Problem set 9 is due today at 23:59, Quiz 6 tomorrow at 14:00, and Essay draft on Saturday 26 Dec at 23:59. Old essay, Lab report 3 and Missed this morning are overdue."]
    # The four tiles of numbers that stood under it went with the second pass at the look (22 December 2026): its first line says them.
    assert not [one for one in ("due-tile", "due-summary", "due-grades") if one in (WEB / "connections.js").read_text(encoding="utf-8")]
    assert played["connecting"]["count"] == {"cls": "count link asking", "words": "6 due", "title": "To do in the next 7 days, with what is overdue. The list is on Home."}


def test_a_sections_calendar_events_unfold_under_it_as_rows_of_their_own(played):
    drawn = rows(played["connecting"]["unfolded"])
    assert drawn["Lab safety day"] == {"title": "Lab safety day", "tag": None, "from": "", "sub": "Tue", "done": False, "tick": None, "buttons": ["Start on it"]}  # no link: no Open; and a class meeting is hidden by its series, not ignored
    assert drawn["Morning lecture"]["done"] is True and drawn["Open house today"]["done"] is False


def test_a_window_opened_again_shows_what_was_kept_and_reads_again_once(played):
    told = played["reopened"]
    assert told["calls"] == [["connections"], ["check_connections"]] and told["askedOnce"] == 1  # pressed twice more while it read
    assert told["reading"]["card"][0] == ["Reading…", "off"] and told["reading"]["panel"]["source"] == "Canvas · reading…" and told["reading"]["panel"]["refresh"] == [["Read again", "off"]]
    assert titles(told["reading"]["panel"])["Overdue"] == OVERDUE  # the kept list is there while it reads


def test_a_read_that_failed_keeps_the_list_and_says_why_and_how_old_it_is(played):
    failed = played["reopened"]["failed"]
    trouble = "Your school's Canvas is having trouble right now."
    assert failed["card"]["status"] == ["status wait", "Couldn't be read"] and failed["card"]["quiet"] == [["part-quiet bad", trouble]]
    assert failed["card"]["buttons"][0] == ["Read again", "on"]
    assert failed["panel"]["notes"][0] == ["part-quiet bad", f"{trouble} This is what was read {READS_AT}."] and titles(failed["panel"])["Today"] == without_events(TODAY)


def test_later_things_unfold_a_row_opens_at_its_own_link_and_the_count_leads_to_the_list(played):
    told = played["reopened"]
    assert titles(told["unfolded"])["Later"] == without_events(LATER) and told["unfolded"]["groups"][-1]["fold"] == "1 calendar event"
    assert told["unfolded"]["more"] == "Show less" and told["folded"] == "and 2 more after that"
    assert told["opened"] == [["open_link", f"{BASE}/courses/1/assignments/1"], ["open_link", f"{BASE}/courses/2/assignments/2"]]
    assert told["went"] == ["home"]


def test_read_again_by_hand_and_what_the_apps_side_says_by_itself_are_both_drawn(played):
    again = played["reopened"]["readAgain"]
    assert again["panel"]["groups"] == [] and again["panel"]["empty"] == ["Nothing in the next 7 days."] and again["panel"]["more"] == "1 thing after that"
    assert again["count"]["words"] == "0 due" and again["count"]["cls"] == "count link"  # nothing overdue: not amber
    heard = played["reopened"]["heard"]
    assert heard["drewAgain"] == 1  # the one real listing; what is no listing is passed over
    assert heard["page"]["facts"][:2] == [["Connected by", "Calendar link"], ["Noir reads", FEED_WAY.reads]]
    # Where a place can't tell what was handed in, the summary says nothing is called overdue from it.
    assert heard["panel"]["summary"][1].endswith("Nothing is shown as overdue from Canvas's calendar link: it can't tell what you've handed in, so tick Done when you have.")


def test_disconnecting_asks_first_and_then_nothing_of_it_is_listed(played):
    told = played["reopened"]
    assert told["keptOnNo"] == 0
    done = told["disconnect"]
    assert done["asked"][0] == {"title": "Disconnect Canvas?", "yes": "Disconnect", "danger": True,
                                "text": "Noir forgets what it was given for it, and what it read from it is no longer listed. Nothing changes at the place itself."}
    assert done["calls"] == [["disconnect", "canvas"]] and done["page"]["status"] == ["status off", "Not connected"] and done["panel"] is None and done["count"] is None


def test_nothing_due_is_said_and_a_window_that_is_not_the_app_offers_nothing(played):
    quiet = played["quiet"]
    assert quiet["empty"]["groups"] == [] and quiet["empty"]["empty"] == ["Nothing with a date in the next four weeks."] and quiet["empty"]["badge"] == "" and quiet["count"]["words"] == "0 due"
    assert quiet["outside"] == {"page": {"title": "Connections", "notices": ["Not running inside the app, so there is nothing to connect to."], "cards": []}, "panel": None, "count": None}


# ---------------------------------------------------------------- what the scripts may and may not do


def test_the_page_knows_no_place_by_name_keeps_nothing_and_has_no_clock_of_its_own():
    page, sums = (WEB / "connections.js").read_text(encoding="utf-8"), (WEB / "due.js").read_text(encoding="utf-8")
    for text in (page, sums):
        assert not re.search(r"canvas|panopto|instructure|gradescope", text, re.I)  # a place is its declaration, never a name in the page
        assert not re.search(r"localStorage|sessionStorage|document\.cookie|indexedDB|setTimeout|setInterval|fetch\(|XMLHttpRequest", text)
    # Of the store, the page uses the way to the app's side, reads which Space a course has, the store's own rule for when two
    # names are one course, whether Noir has a draft of a thing (being written, ready, checked), and which thing a task is about: it writes nothing there, so
    # nothing of a connection can reach workspace.json from this page.
    assert set(re.findall(r"\bstore\.(\w+)", page)) == {"api", "inApp", "spaceFor", "courseKey", "draftsOf", "runOf", "inReview", "isAbout"} and "store" not in sums
    assert set(re.findall(r"\bapi\(\)\.(\w+)", page)) == {"connections", "check_connections", "connect", "disconnect", "open_link", "sign_in_place", "stop_connecting",
                                                          "agree_place", "mark_done", "ignore_thing", "hide_course", "choose_series", "paste_list", "remove_list", "match_course", "sort_thing",
                                                          # the card of a place read by the helper in the user's browser: read now, and show its folder
                                                          "read_place_now", "show_helper",
                                                          # which part of its course's grade a thing is, when the user says so
                                                          "part_thing"}
    assert 'setting.kind === "secret"' in page and SECRET == "secret"
    # What is typed is read out of the boxes only inside the call that hands it over.
    assert page.count(".value]") == 2 and "await api().connect(one.key, way, Object.fromEntries(" in page and "await api().connect(one.key, way.key, { ...Object.fromEntries(" in page


def test_the_window_loads_the_sums_before_the_page_and_shows_the_page_in_its_lists():
    index = (WEB / "index.html").read_text(encoding="utf-8")
    order = re.findall(r'<script src="(\w+\.js)">', index)
    assert order.index("store.js") < order.index("due.js") < order.index("kit.js") < order.index("connections.js") < order.index("ops.js") < order.index("pages.js")
    # Since the tabs of 22 December 2026 the Connections page is no longer in the side list: it is one of the words across the top
    # of Settings (tests/test_workspace_shell.py plays that), and Home still draws what is due.
    pages = (WEB / "pages.js").read_text(encoding="utf-8")
    assert '["connections", "Connections"]' in (WEB / "app.js").read_text(encoding="utf-8")
    assert "connections: () => window.noir.connections.page()" in pages and "connections().duePanel()" in pages
    assert "window.noir.connections.dueCount()" in (WEB / "ops.js").read_text(encoding="utf-8")
    kit = (WEB / "kit.js").read_text(encoding="utf-8")
    assert all(f"    {name}: " in kit for name in ("connections", "refresh", "due"))


# ---------------------------------------------------------------- the app's side


class Window:
    def __init__(self):
        self.ran = []

    def evaluate_js(self, script):
        self.ran.append(script)


def test_a_window_given_no_connections_has_a_practice_runs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    bridge = Bridge(SavedWorkspace(None))
    told = bridge.connections()
    assert told["practice"] is True and told["note"] == PRACTICE and [one["key"] for one in told["connections"]] == ["canvas", "panopto", "gradescope"]
    done = bridge.connect("canvas", "token", {"address": "canvas.school.test", "token": "anything"})  # the internet is shut in a test: nothing is fetched
    assert done["ok"] is True and len(done["listing"]["due"]["items"]) == 6 and isinstance(bridge._connections._keys, MemoryKeys)
    assert bridge.check_connections()["due"]["sources"][0]["name"] == "Canvas"
    assert bridge.disconnect("canvas")["due"] == {"items": [], "undated": [], "rest": [], "terms": [], "standing": [], "parts": [], "sources": [], "repeats": [], "hidden": []} and list(tmp_path.iterdir()) == []


def test_the_window_hands_what_was_typed_to_noirs_connections_and_nothing_of_it_to_the_workspace(tmp_path):
    keys, school, saved = MemoryKeys(), School(), SavedWorkspace(tmp_path / "workspace.json")
    places = Connections(path=tmp_path / "connections.json", keys=keys, get=school, now=lambda: NOW)
    bridge = Bridge(saved, connections=places)
    bridge.save(json.dumps({"version": 1, "spaces": []}))
    done = bridge.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    assert done["ok"] is True and keys.held == {"canvas:token": TOKEN} and bridge.connections() == done["listing"]
    for kept in tmp_path.iterdir():
        assert TOKEN not in kept.read_text(encoding="utf-8"), kept.name
    assert json.loads((tmp_path / "workspace.json").read_text(encoding="utf-8")) == {"version": 1, "spaces": []}
    assert bridge.connect("canvas", "token", "not a form") == {"ok": False, "why": "Your school's Canvas address is needed."}
    assert bridge.connect("canvas", "token", {"address": BASE, "token": "wrong"})["ok"] is False and keys.held == {"canvas:token": TOKEN}  # a refused change leaves what worked


def test_the_window_hands_ticks_series_and_pastes_to_noirs_connections_and_draws_what_they_say(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    local = datetime(2026, 12, 19, 14, 10).astimezone()
    places = Connections(practice=True, now=lambda: local)
    bridge = Bridge(SavedWorkspace(None), connections=places)
    places.connect("canvas", "feed", {"link": f"{BASE}/feeds/calendars/user_x.ics"})
    seen = bridge.paste_list("gradescope", "BIO 201", PASTE, "canvas")
    assert seen == places.paste("gradescope", "BIO 201", PASTE, "canvas") and seen["found"] == 3 and "listing" not in seen
    kept = bridge.paste_list("gradescope", "BIO 201", PASTE, "canvas", True)
    assert kept["listing"] == places.listing() and [one["course"] for one in kept["listing"]["connections"][2]["state"]["lists"]] == ["BIO 201"]
    first = places.listing()["due"]["items"][0]["id"]
    assert bridge.mark_done(first, True)["listing"]["due"]["items"][0]["ticked"] is True and places.listing()["due"]["items"][0]["ticked"] is True
    assert "ticked" not in bridge.mark_done(first, 0)["listing"]["due"]["items"][0]  # anything falsy is off
    assert bridge.choose_series("canvas", "BIO 201", "Lecture", "hide")["listing"]["due"]["hidden"][0]["title"] == "Lecture" and places.listing()["due"]["hidden"]
    assert bridge.remove_list("gradescope", "BIO 201") == places.listing() and places.listing()["connections"][2]["state"]["connected"] is False
    # A practice run keeps nothing: not here, and not where Noir keeps its data (looking only here, this could never fail).
    assert list(tmp_path.iterdir()) == [] and not (connections_path()).exists()


def test_what_was_read_with_nobody_asking_is_told_to_the_page(tmp_path):
    places = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=School(), now=lambda: NOW)
    bridge = Bridge(SavedWorkspace(None), connections=places)
    bridge._told_places(places.listing())  # before there is a window: nothing to tell, and no error
    bridge._window = Window()
    places.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    bridge._told_places(places.check())
    assert len(bridge._window.ran) == 1 and bridge._window.ran[0].startswith("window.noir.connections.heard({")
    told = json.loads(bridge._window.ran[0][len("window.noir.connections.heard("):-1])
    assert told == places.listing() and TOKEN not in bridge._window.ran[0]


def test_the_real_window_is_given_noirs_own_connections_and_a_practice_one_is_not():
    text = Path(workspace.__file__).read_text(encoding="utf-8")
    real = text[text.index("    if not args.practice:"):]
    assert "bridge._connections = Connections(opener=sign_in_window)" in real and "bridge._connections.watch(bridge._told_places)" in real
    # Only there: a practice run and every test keep away from the password store, and open no sign-in window.
    assert text.count("Connections(opener=sign_in_window)") == 1 and "Connections()" not in text and text.count("def sign_in_window(") == 1


# ---------------------------------------------------------------- step 5: the week's summary, repeats, Done, pasted lists


def test_a_class_that_repeats_is_offered_for_hiding_from_home_and_hiding_it_is_the_apps_sides_to_keep(played):
    five = played["stepFive"]
    home = five["home"]
    assert home["offers"] == [{"text": "“Lecture” in BIO 201 is on your list 6 times. It looks like something that repeats."
                                       "Hidden in Noir only: Canvas keeps it, and you can show it again.", "buttons": ["Hide it from Home", "Keep it"]}]  # no Space for BIO 201 yet
    assert [group["fold"] for group in home["groups"]] == ["", "3 calendar events"]  # folded before anything is hidden
    assert five["course"]["offers"] == [] and five["course"]["hidden"] == [] and five["course"]["summary"] is None  # offered on Home only, where it is hidden
    assert [row["title"] for row in rows(five["unfolded"]).values()].count("Lecture") == 1  # by title: three rows of one name
    assert sum(row["title"] == "Lecture" for group in five["unfolded"]["groups"] for row in group["rows"]) == 3
    hid = five["hid"]
    assert hid["calls"] == [["choose_series", "canvas", "BIO 201", "Lecture", "hide"]]
    assert hid["home"]["offers"] == [] and hid["home"]["hidden"] == [["Hidden from Home: Lecture, BIO 201 (6)", ["Show again"]]]
    assert all(group["fold"] == "" for group in hid["home"]["groups"]) and hid["home"]["summary"][0] == "This week: 3 to hand in and 1 quiz"  # hidden classes change no count
    # The course's own Space still lists them, folded.
    assert hid["course"]["title"] == "Due in BIO 201" and [group["fold"] for group in hid["course"]["groups"]] == ["3 calendar events"]
    # Shown again is kept on purpose: back in the list, and not offered again.
    assert five["shownAgain"]["call"] == ["choose_series", "canvas", "BIO 201", "Lecture", "show"]
    assert five["shownAgain"]["home"]["offers"] == [] and five["shownAgain"]["home"]["hidden"] == [] and five["shownAgain"]["home"]["groups"][1]["fold"] == "3 calendar events"


def test_the_summary_says_how_much_is_to_hand_in_and_when_and_that_a_calendar_link_cant_say_what_is_overdue(played):
    said = played["stepFive"]["home"]["summary"]
    # A quiz is sat, by its name: counted apart from what is to hand in, and said in a sentence of its own.
    assert said == ["This week: 3 to hand in and 1 quiz",
                    "Problem set 9 is due today at 23:59, Reading response on Monday at 09:00, and Essay draft on Wednesday at 23:59. Quiz 6 is on Tuesday at 14:00. "
                    "Nothing is shown as overdue from Canvas's calendar link: it can't tell what you've handed in, so tick Done when you have."]
    assert played["stepFive"]["home"]["badge"] == "4 to do"  # the lectures are not to do; the quiz is


def test_a_quiz_is_counted_as_one_and_never_pushes_an_exam_out_of_the_sentence(played):
    """Short quizzes written in lecture stood among the exams (the user, 26 December 2026: "Not as exams")."""
    said = played["quizzes"]
    assert said["head"] == "This week: 1 to hand in, 1 exam, 4 quizzes"
    assert said["text"] == "Essay is due on Monday at 17:00. Midterm 2 is on Friday at 09:00, Lecture 12/20 tomorrow at 09:00, Lecture 12/21 on Monday at 09:00, and 2 more."
    assert said["counts"] == {"toHand": 1, "exams": 1, "quizzes": 4, "others": 0, "todo": 6}
    assert said["onlyQuiz"] == "This week: 0 to hand in and 1 quiz" and said["settled"] == "This week: 0 to hand in"  # one ticked Done is no longer coming
    # What Noir takes a thing for is no label (the user, the same day: "We shouldn't make every assignment if its a quiz or exam
    # or something"). A label is the syllabus's own part, said where the thing's name doesn't say it already; or the user's own word.
    assert said["words"] == ["", "", "", ""]
    assert said["parts"] == ["Lecture quizzes", "", "", "Exams", "Essay 1"] and said["theirs"] == ["Quiz", "", "Exam", "Other", ""]
    assert said["placed"] == ["Under Pretests on the syllabus, 5% of the grade.", "Under Homework in The Place, 20% of the grade.", "You put this under Pretests, 5% of the grade.", "You put this under Pretests.",
                              "You said this is not part of the grade.",
                              "The syllabus doesn't list this one. Choose which part it is, and that is what it's called here.", "The Place keeps this in no part of the grade. Choose which part it is, and that is what it's called here.",
                              "Noir found no list of the parts of this course's grade, so this has no label. You can say what it is.", "You said what this is."]
    assert said["known"] is None  # its part is said already: nothing more of what settled how it is counted
    assert said["counted"] == [
        {"says": "Counted as a quiz, not an exam: it is graded under Lecture quizzes, 10% of the grade.", "words": ""},
        {"says": "Counted as a quiz, not homework. Its syllabus says: ", "words": "Quizzes are written in class."},
        {"says": "Counted as an exam: it is graded under Quizzes, 45% of the grade.", "words": ""},
        {"says": "Counted as homework, not an exam: it is graded under Pretests.", "words": ""}, None, None]
    assert said["menus"] == [["hand_in", "exam", "quiz", "other"], ["exam", "quiz", "event"]]


def test_a_place_read_from_a_paste_has_a_sheet_that_reads_it_before_anything_is_kept(played):
    five = played["stepFive"]
    pasted = CATALOG["gradescope"]
    sheet = five["sheet"]
    assert sheet["title"] == "Add from Gradescope" and sheet["fields"] == ["Which course is this?", "The list"] and sheet["placeholder"] == pasted.pastes.placeholder
    assert sheet["quiet"] == [["part-quiet", pasted.way("paste").note], ["part-quiet", pasted.pastes.stale]] and sheet["actions"] == ["Cancel", "Add them"]
    # The courses another place names come first, so the list joins the course it is; another course is typed.
    assert sheet["options"] == [["BIO 201", "BIO 201"], ["ENGL 110", "ENGL 110"], ["MATH 240", "MATH 240"], ["\u0000other", "Another course"]] and sheet["value"] == "BIO 201"
    assert sheet["namedHidden"] is True and sheet["another"]["namedHidden"] is False and sheet["another"]["read"] == []
    assert sheet["askedEmpty"] == 0  # nothing pasted, nothing asked
    assert sheet["read"] == ["Found 3 assignments with a due date.", "Quiz 6 · Tue 17:00Lab report 3 · Wed 23:59Problem set 5 · Thu 17:00",
                             "1 is already on Canvas (Quiz 6), so it's shown once.",
                             "Lab report 3 is also on Canvas, due Thu 17 Dec, 23:59: both are shown, since the dates don't agree.",
                             "1 line had no due date and was left out: Lab report 4."]
    # A refusal stays in the sheet; kept, it closes and says what was added. The text goes to the app's side whole, and only there.
    assert sheet["refused"] == {"closes": False, "why": [["part-quiet bad", "Paste the course's list first."]]}
    assert sheet["kept"] == {"closes": True, "toasts": ["Added 3 assignments for BIO 201."]}
    assert sheet["calls"] == [["paste_list", "gradescope", "BIO 201", 1, "canvas", False]] + [["paste_list", "gradescope", "BIO 201", len(PASTE), "canvas", False]] * 2 \
        + [["paste_list", "gradescope", "BIO 201", len(PASTE), "canvas", True]] * 2  # the first, answered last, drew nothing: what is shown is the newest paste's


def test_a_thing_both_places_list_on_one_day_is_one_row_and_on_different_days_two_each_saying_so(played):
    home = rows(played["stepFive"]["pasted"]["home"])
    assert home["Quiz 6"] == {"title": "Quiz 6", "tag": ["due-tag", "Not handed in"], "from": "Canvas · Gradescope", "sub": "BIO 201 · Tue 14:00 · as pasted 14:10",
                              "done": False, "tick": "false", "buttons": ["Start on it", "Ignore"]}  # the earlier time; where it stands as the paste said
    assert home["Lab report 3"]["from"] == "Gradescope" and home["Lab report 3"]["sub"] == "BIO 201 · Wed 23:59 · also on Canvas, due Thu 17 Dec, 23:59 · as pasted 14:10"
    assert home["Lab report 3"]["tick"] is None and home["Lab report 3"]["buttons"] == []  # handed in, as pasted: nothing to tick or start
    assert home["Problem set 5"] == {"title": "Problem set 5", "tag": ["due-tag", "Not handed in"], "from": "Gradescope", "sub": "BIO 201 · Thu 17:00 · as pasted 14:10",
                                     "done": False, "tick": "false", "buttons": ["Start on it", "Ignore"]}
    assert home["Problem set 9"]["from"] == "" and played["stepFive"]["pasted"]["home"]["source"] == f"Canvas · read {READS_AT} · Gradescope pasted {READS_AT}"
    # A course's Space lists the pasted list's things with its own, the list joining the course the calendar names.
    assert [row["title"] for row in played["stepFive"]["pasted"]["course"]["groups"][0]["rows"]] == ["Quiz 6", "Lab report 3", "Problem set 5"]
    card = played["stepFive"]["pasted"]["card"]
    assert card["status"] == ["status go", "1 course added"] and ["BIO 201", "3 assignments · pasted 14:10", "Paste againRemove"] in card["facts"]


def test_done_is_ticked_on_the_apps_side_and_drawn_from_what_it_hands_back(played):
    five = played["stepFive"]
    assert five["ticks"] == 5  # what a place can't say was handed in, or said only as pasted, and is still to do; never a calendar event
    ticked = five["ticked"]
    assert ticked["calls"] == [["mark_done", "canvas:feed:event-assignment-2", True]]
    row = rows(ticked["home"])["Problem set 9"]
    assert row["tag"] == ["due-tag ok", "Done"] and row["done"] is True and row["tick"] == "true" and row["buttons"] == []
    assert ticked["home"]["summary"][0] == "This week: 3 to hand in and 1 quiz" and ticked["home"]["badge"] == "4 to do"


def test_removing_a_pasted_list_asks_first(played):
    five = played["stepFive"]
    assert five["removeOnNo"] == 0
    assert five["removed"]["asked"] == {"title": "Remove BIO 201's list?", "text": "What was pasted for BIO 201 is no longer listed. Nothing changes at Gradescope.", "yes": "Remove", "danger": True}
    assert five["removed"]["calls"] == [["remove_list", "gradescope", "BIO 201"]] and five["removed"]["card"]["status"] == ["status off", "Not connected"]


def test_two_rows_of_one_name_dated_differently_each_say_where_they_are_from_and_where_else(played):
    twins = played["stepFive"]["twins"]
    assert [(one["from"], one["sub"]) for one in twins] == [("Canvas", "BIO 201 · Tue 14:00 · also on Gradescope, due Wed 23 Dec, 17:00"),
                                                           ("Gradescope", "BIO 201 · Wed 17:00 · also on Canvas, due Tue 22 Dec, 14:00 · as pasted 14:10")]


# ---------------------------------------------------------------- what the review of step 5 found (each failed before it was put right)


def test_paste_again_opens_on_that_lists_own_course_a_course_no_other_place_names_included(played):
    again = played["reviewed"]["pasteAgain"]
    assert again["known"] == {"value": "MATH 240", "named": "", "namedHidden": True}
    assert again["another"] == {"value": "Another course", "named": "CHEM 101", "namedHidden": False}
    assert again["kept"] == ["paste_list", "gradescope", "CHEM 101", len("Stoich worksheet\tDec 22 at 5:00PM"), "", True]  # its own course, of no other place


def test_a_courses_panel_says_only_what_its_own_places_can_and_cant_tell(played):
    chem, bio = played["reviewed"]["chem"], played["reviewed"]["bio"]
    assert chem["source"] == f"Gradescope pasted {READS_AT}" and not any("dates only" in text for _, text in chem["notes"])
    assert bio["source"].startswith("Canvas · read") and any("dates only" in text for _, text in bio["notes"])


def test_a_tick_on_a_pasted_thing_the_paste_called_not_handed_in_can_be_taken_off(played):
    untick = played["reviewed"]["untick"]
    assert untick["box"] == "true" and untick["call"][0] == "mark_done" and untick["call"][2] is False


def test_the_offer_to_hide_a_class_says_its_courses_space_lists_it_only_where_there_is_one_and_keep_it_keeps_it(played):
    lone, spaced = played["reviewed"]["noSpace"][0]["text"], played["reviewed"]["space"][0]["text"]
    assert lone.endswith("Hidden in Noir only: Canvas keeps it, and you can show it again.")
    assert spaced.endswith("Hidden in Noir only: Canvas keeps it, and BIO 201's Space still lists it.")
    assert played["reviewed"]["keepIt"] == [["choose_series", "canvas", "BIO 201", "Lecture", "keep"]]


def test_a_course_panel_has_no_line_for_what_is_hidden_from_home(played):
    assert played["stepFive"]["hid"]["course"]["hidden"] == [] and played["stepFive"]["hid"]["home"]["hidden"]


def test_with_only_a_pasted_list_and_nothing_still_to_come_the_panel_says_so(played):
    assert played["reviewed"]["pastedOnly"]["empty"] == ["Nothing on the lists you pasted is still to come."]


def test_the_summary_says_each_week_in_its_own_words(played):
    said = played["reviewed"]["summaries"]
    assert said["one"]["text"] == "Essay is due tomorrow at 17:00." and said["one"]["head"] == "This week: 1 to hand in"
    assert said["whole"]["text"] == "Essay is due tomorrow."  # a day with no time is said with none
    assert said["none"]["text"] == "Nothing to hand in in the next 7 days."
    assert said["overdueOne"]["text"].endswith(" One is overdue.") and said["two"]["text"].endswith(" One and Two are overdue.")
    assert said["five"]["text"].endswith(" One, Two, Three and 2 more are overdue.") and said["five"]["head"] == "This week: 0 to hand in, 5 overdue"
    assert said["passedToday"]["text"] == "Evening task is due today at 20:00." and said["passedToday"]["head"] == "This week: 1 to hand in"
    assert said["stale"]["text"] == "Nothing to hand in in the next 7 days." and played["reviewed"]["staleGroups"] == {"overdue": 0, "todo": 0}  # ticked: not overdue
    # A calendar event is never work to hand in: a week of them alone has nothing to hand in.
    assert said["events"]["text"] == "Nothing to hand in in the next 7 days." and set(said["events"]) == {"head", "text", "grades", "late"}
    assert played["reviewed"]["dated"] == {"whole": "Tue 22 Dec", "timed": "Tue 22 Dec, 17:00"}


def test_what_a_paste_was_read_as_counts_what_it_doesnt_name(played):
    assert played["reviewed"]["readOut"][2:] == [
        "2 are already on Canvas (Quiz 6, Quiz 7), so they're shown once.",
        "2 were due more than 14 days ago, so they aren't listed.",
        "7 lines had no due date and were left out: A, B, C, D, E, …."]


# ---------------------------------------------------------------- the second review (21 December 2026)


def test_a_new_list_opens_on_a_course_with_none_yet_and_says_whose_list_it_would_take_the_place_of(played):
    fresh = played["secondReview"]["fresh"]
    assert fresh["value"] == "ENGL 110"  # BIO 201 has a list already: on it, Add them took that list's place, its ticks with it
    assert fresh["read"][1] == f"Add them takes the place of BIO 201's list, pasted {READS_AT}, with 3 assignments."


def test_a_list_pasted_again_under_its_own_name_keeps_the_place_it_joined(played):
    assert played["secondReview"]["keptOf"] == [["CHEM 101", "canvas"], ["CHEM 102", ""]]


def test_a_courses_panel_counts_both_places_of_a_row_both_list_and_shows_only_its_own_places_trouble(played):
    joined = played["secondReview"]["joined"]
    assert joined["source"] == f"Canvas · read {READS_AT} · Gradescope pasted {READS_AT}"  # every row of it is one both list
    troubled = played["secondReview"]["troubled"]
    assert not any("having trouble" in text for _, text in troubled["chem"])  # a course only pasted: the calendar's trouble isn't its
    assert any("having trouble" in text for _, text in troubled["math"])


def test_a_courses_panel_says_when_its_own_list_was_pasted(played):
    assert played["secondReview"]["times"] == {"chem": "Gradescope pasted 10:00", "home": "Gradescope pasted 14:00", "removed": "Gradescope pasted 10:00"}


def test_a_course_whose_joined_place_was_disconnected_is_no_longer_offered_as_that_places(played):
    assert played["secondReview"]["goneChoices"] == ["Another course"]


def test_the_empty_line_says_both_what_was_pasted_and_what_was_never_read(played):
    assert played["secondReview"]["neverRead"] == ["Nothing on the lists you pasted is still to come, and Canvas hasn't been read yet."]
    assert played["secondReview"]["nothingRead"] == ["Nothing has been read yet."]


def test_what_is_too_long_past_is_said_with_how_far_back_is_listed(played):
    read = played["secondReview"]["oldRead"]
    assert read[0] == "Found 1 assignment with a due date." and "1 was due more than 14 days ago, so it isn't listed." in read


def test_a_courses_space_is_found_from_whichever_place_lists_it_however_it_writes_the_course(played):
    spaced = played["secondReview"]["spaced"]
    assert spaced and all("BIO 201" in buttons for _, buttons in spaced)  # a Space tied to "bio  201" at Gradescope, found for Canvas's rows


@pytest.mark.skipif(sys.platform != "win32", reason="the guard is Windows' own named mutex")
def test_one_workspace_window_at_a_time_on_one_data_folder(tmp_path):
    assert workspace.first_workspace(tmp_path / "a") is True
    assert workspace.first_workspace(tmp_path / "a") is False  # a second window on the same folder: its ticks would go at the other's next read
    assert workspace.first_workspace(tmp_path / "b") is True  # another folder (a practice run's, a test's) is its own


def test_a_second_workspace_brings_the_first_forward_and_opens_nothing(monkeypatch):
    told = []
    monkeypatch.setattr(workspace, "first_workspace", lambda folder: False)
    monkeypatch.setattr(workspace, "_bring_forward", lambda: told.append("forward") or True)
    monkeypatch.setitem(sys.modules, "webview", None)  # importing it would fail the test: nothing is opened
    # The window may be closed to the clock, where only the copy that is running can show it: it is rung for first, then brought forward.
    monkeypatch.setattr(background.Doorbell, "ring", lambda bell: told.append("rung") or True)
    monkeypatch.setattr(workspace, "SHOW_SECONDS", 0)
    assert workspace.main([]) == 0 and told == (["rung", "forward"] if sys.platform == "win32" else ["forward"])
    # Started with Windows while one is open already: that one is left as it is.
    told.clear()
    assert workspace.main(["--quiet"]) == 0 and told == []


@pytest.mark.skipif(sys.platform != "win32", reason="the guard is Windows' own named mutex")
def test_a_workspace_open_in_another_process_holds_its_folder_until_it_closes(tmp_path):
    # As two windows really are: two programs. While the other holds the folder this one is told so; once it has gone, the folder is free.
    # It ends when its input closes: a venv's python.exe on Windows is a launcher, and killing it leaves the real Python running.
    holder = subprocess.Popen([sys.executable, "-c", "import sys; from pathlib import Path; from concierge.ui import workspace; "
                               "print(workspace.first_workspace(Path(sys.argv[1])), flush=True); sys.stdin.read()", str(tmp_path / "data")],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=Path(__file__).parent.parent)
    try:
        assert holder.stdout.readline().strip() == "True"
        assert workspace.first_workspace(tmp_path / "data") is False and workspace.first_workspace(tmp_path / "DATA") is False  # Windows' folder names ignore case
    finally:
        holder.stdin.close()
        holder.wait(timeout=30)
    assert workspace.first_workspace(tmp_path / "data") is True



def test_the_paste_sheet_offers_each_course_once_however_a_list_joined_to_it_writes_it(played):
    choices = played["secondReview"]["choices"]
    assert [one for one in choices if "201" in one] == ["BIO 201"] and choices[-1] == "Another course"


def test_a_second_workspace_restores_the_first_only_if_it_was_minimized_and_asks_it_of_the_window():
    # ShowWindow's restore took a maximized window down to its normal size; called from outside the window's thread, the app's
    # own window came back with its page black. As the app's window does it: IsIconic, then SC_RESTORE posted to the window.
    called = workspace._bring_forward.__code__.co_names  # the names the code reaches, not its comments
    assert "IsIconic" in called and "PostMessageW" in called and "ShowWindow" not in called and 0xF120 in workspace._bring_forward.__code__.co_consts
