"""The window's side of Gradescope checked for the user (21 December 2026): the card with its
two ways, the sheet that says everything before anything opens, the wait for a sign-in made
in a window of the app's own, each course with which of the user's courses it is, what is new
since yesterday on Home, and a place that wants a sign-in again or stopped being checked.

The page's scripts are played with Node by tests/workspace_gradescope.js. What the page is
told is the engine's own: the listings are made here by the real `Connections` against the
made-up Gradescope of tests/test_gradescope_check.py, so no time or word here is the play's."""

import json
import shutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from concierge.connections import CATALOG, CHECK_SECONDS, NOT_TAKEN, gradescope
from concierge.connections.shape import moment
from tests.test_gradescope_check import BASE, COOKIES, MATH, NOW, PERSON_PAGE, Home, Reply, canvas_state, course_page, on_canvas, row, stamp

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_gradescope.js")
WEB = Path(__file__).parents[1] / "concierge" / "ui" / "workspace" / "web"
PASTE = "Lab report 3\tNo Submission\tDec 12 at 9:00AM\tDec 19 at 11:59PM\nQuiz 5\tSubmitted\tDec 12\tDec 24 at 11:59PM"
PLACE = CATALOG["gradescope"]
WAY = PLACE.way("check")
SHEET = WAY.consent
OFFERED = [["Sign in to Gradescope", "btn primary", "on"], ["Paste a course's list", "btn", "on"]]
CHECKED = [["Check now", "btn", "on"], ["Paste a list instead", "btn", "on"], ["Sign out", "btn danger-quiet", "on"]]
WAITING = [["Show the sign-in window", "btn", "on"], ["Stop waiting", "btn", "on"]]
COURSES = [["BIO 201", "BIO 201"], ["ENGL 110", "ENGL 110"], ["Math for engineers", "Math for engineers"], ["own", "A course of its own"]]
IN_THE_WINDOW = "Sign in on Gradescope's own page, in the window that opened."


def clock(when: datetime) -> str:
    """A moment as the page writes it: the hour and minute on this computer's own clock."""
    return when.astimezone().strftime("%H:%M")


def listings(tmp_path) -> dict:
    """What a page is told at each point of a term, by the engine itself. Canvas is there by its calendar link, with a course
    Gradescope names the same way, one it names otherwise, and one Gradescope doesn't have."""
    home = Home(tmp_path, state=canvas_state(on_canvas("Lab report 3", -2), on_canvas("Problem set 9", 0, course="Math for engineers"), on_canvas("Problem set 11", 9, course="Math for engineers"),
                                             on_canvas("Essay draft", 2, course="ENGL 110")))
    told = {"now": moment(NOW), "before": home.here.listing()}
    told["began"] = home.here.connect("gradescope", "check", {"agreed": True})
    told["waiting"] = told["began"]["listing"]
    told["again"] = home.here.sign_in("gradescope")
    home.windows[-1].reaches(f"{BASE}/account", COOKIES)
    told["checked"] = home.here.listing()
    told["matched"] = home.here.goes("gradescope", "102", "Math for engineers", "canvas")["listing"]
    told["previewEnds"], told["pastedChars"] = home.here.paste("gradescope", "BIO 201", PASTE), len(PASTE)
    # Three hours on, two more are posted: one Canvas has already, one nothing else lists.
    home.site.pages["/courses/102"] = course_page(*MATH, row("Problem set 11", stamp(9)), row("Problem set 12", stamp(5)))
    home.later()
    home.here.check("gradescope")
    told["newer"], told["newerAt"] = home.here.listing(), moment(home.now)
    told["ticked"] = home.here.mark("gradescope:math240:problem set 12", True)["listing"]
    # Gradescope ends the sign-in; the user signs in again; then Gradescope turns the check away; then one course can't be read.
    home.site.session = "ended"
    home.later()
    home.here.check("gradescope")
    told["out"], told["outAt"] = home.here.listing(), moment(home.now)
    told["signingAgain"] = home.here.sign_in("gradescope")
    home.windows[-1].reaches(f"{BASE}/account", [{"name": "_gradescope_session", "value": "ended", "domain": "www.gradescope.com"}])
    told["back"] = home.here.listing()
    home.site.answers["/account"] = Reply(200, PERSON_PAGE)
    home.later()
    home.here.check("gradescope")
    told["stopped"] = home.here.listing()
    del home.site.answers["/account"]
    home.site.answers["/courses/101"] = Reply(404, "")
    home.here.check("gradescope", asked=True)
    told["unread"] = home.here.listing()
    # A sign-in Gradescope wouldn't take from Noir, in a home of its own; and one that has only a pasted list.
    (tmp_path / "bad").mkdir()
    bad = Home(tmp_path / "bad")
    bad.site.answers["/account"] = Reply(401, "")
    bad.here.connect("gradescope", "check", {"agreed": True})
    bad.windows[0].reaches(f"{BASE}/courses/101", COOKIES)
    told["failed"] = bad.here.listing()
    (tmp_path / "pasted").mkdir()
    pasted = Home(tmp_path / "pasted")
    told["pasted"] = pasted.here.paste("gradescope", "BIO 201", PASTE, keep=True)["listing"]
    told["pastedWaiting"] = pasted.here.connect("gradescope", "check", {"agreed": True})["listing"]
    return told


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    tmp_path = tmp_path_factory.mktemp("gradescope-page")
    told = listings(tmp_path)
    handed = tmp_path / "told.json"
    handed.write_text(json.dumps(told), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(handed)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return {**json.loads(done.stdout), "told": told}


# ---------------------------------------------------------------- before anything is connected


def test_with_nothing_connected_the_card_offers_each_way_with_what_it_does(played):
    card = played["offered"]["card"]
    assert card["status"] == ["status off", "Not connected"] and card["facts"] == [["Leaves this computer", PLACE.leaves]] and card["buttons"] == OFFERED
    paste = PLACE.way("paste")
    assert card["ways"] == [{"name": "Check it for me", "quiet": [WAY.about, WAY.note], "buttons": [OFFERED[0]]},  # the one that needs nothing from the user afterwards comes first
                            {"name": "Pasted list", "quiet": [paste.about, paste.note], "buttons": [OFFERED[1]]}]
    assert "terms don't allow" in WAY.note  # said on the card, before the sheet says it again
    assert played["offered"]["askedAtOpen"] == [["connections"], ["check_connections"]]


def test_the_sheet_says_what_the_way_declares_and_nothing_is_asked_until_the_box_is_ticked(played):
    told = played["offered"]
    assert told["sheet"] == {"title": SHEET.title, "facts": [list(pair) for pair in SHEET.told], "warning": SHEET.warning, "quiet": [], "agree": SHEET.agree, "ticked": False,
                             "fields": [{"label": "Which Gradescope", "hint": WAY.settings[0].where, "value": gradescope.SITE, "type": "text"}],
                             "actions": [["Cancel", ""], [SHEET.go, "primary"]]}
    assert told["unticked"] == {"stays": True, "said": [["part-quiet bad", "Tick the box first: nothing opens until you have."]], "calls": 0}
    yes = ["connect", "gradescope", "check", {"address": gradescope.SITE, "agreed": True}]
    assert told["refused"] == {"stays": True, "said": [["part-quiet bad", "Gradescope could not be opened here."]], "call": yes}  # the app's side's own reason, in the sheet
    assert told["went"]["call"] == yes and told["went"]["closes"] is True
    assert told["typed"] == ["connect", "gradescope", "check", {"address": "www.gradescope.ca", "agreed": True}]  # another Gradescope, as typed: the app's side decides what it is


def test_while_the_window_waits_the_card_says_so_and_can_show_it_again_or_give_up(played):
    told = played["offered"]
    assert told["went"]["toasts"] == [IN_THE_WINDOW]
    card = told["went"]["card"]
    assert card["status"] == ["status wait", "Waiting for your sign-in"] and card["notices"] == [f"{SHEET.waiting} Nothing is kept until you have."]
    assert card["buttons"] == WAITING and card["ways"] == [] and card["lists"] == []
    assert told["shownAgain"] == {"calls": [["sign_in_place", "gradescope"]], "toast": IN_THE_WINDOW}
    assert told["stopped"]["calls"] == [["stop_connecting", "gradescope"]] and told["stopped"]["card"]["status"] == ["status off", "Not connected"] and told["stopped"]["card"]["buttons"] == OFFERED
    assert told["stopped"]["toasts"] == []
    # The page is never handed the sign-in's address: the window is the app's side's own.
    for name in ("began", "waiting", "again", "signingAgain"):
        assert "/login" not in json.dumps(played["told"][name]) and "open" not in played["told"][name]


def test_once_signed_in_the_page_is_told_and_the_card_says_when_it_checked_and_when_it_will_again(played):
    assert played["offered"]["signedIn"]["toast"] == "Gradescope is connected."
    for card in (played["offered"]["signedIn"]["card"], played["checked"]["card"]):
        assert card["status"] == ["status go", "Checking for you"] and card["buttons"] == CHECKED and card["quiet"] == [] and card["notices"] == []
        assert card["facts"] == [["Connected by", "Check it for me · www.gradescope.com"], ["Noir reads", WAY.reads], ["Leaves this computer", PLACE.leaves],
                                 ["Last checked", f"{clock(NOW)} · next check about {clock(NOW + timedelta(seconds=CHECK_SECONDS))} · 2 courses, 6 assignments"],
                                 ["PDFs brought in", "None yet. Noir brings one in when work you still have to hand in has one."]]
    assert played["checked"]["atOpen"] == [["connections"], ["check_connections"]]  # as the window opens nobody asked: a place left alone stays so
    assert played["checked"]["canvas"] == ["Read again", "Change", "Disconnect"]  # the card of a place with one way is as it was


def test_each_course_says_which_of_the_users_courses_it_is_and_one_nothing_names_alike_is_asked_about(played):
    told = played["checked"]
    bio, math = told["card"]["lists"]
    assert bio == {"name": "BIO 201", "said": "4 assignments · 1 with no due date", "goes": "goes with", "options": COURSES, "value": "BIO 201", "title": "Which of your courses BIO 201 is", "buttons": []}
    assert math == {"name": "MATH 240", "said": "2 assignments", "goes": "", "options": [["ask", "Which of your courses is this?"], *COURSES], "value": "ask",
                    "title": "Which of your courses MATH 240 is", "buttons": []}
    # The answer is the app's side's to keep, with which place names that course; drawn from what it hands back.
    assert told["matched"]["calls"] == [["match_course", "gradescope", "102", "Math for engineers", "canvas"]]
    assert told["matched"]["card"]["lists"][1] == {**math, "goes": "goes with", "options": COURSES, "value": "Math for engineers"}
    assert told["own"] == [["match_course", "gradescope", "102", "", ""], ["match_course", "gradescope", "101", "", ""]]  # a course of its own, for either


def test_check_now_is_the_user_asking_and_is_asked_once_while_it_reads(played):
    assert played["checked"]["checking"] == ["Checking…", "btn", "off"] and played["checked"]["checkNow"] == [["check_connections", True, "gradescope"]]  # asked about this place, and no other


def test_pasting_instead_says_first_that_it_ends_the_check_and_signing_out_asks_first(played):
    told = played["checked"]
    assert told["paste"]["title"] == "Add from Gradescope" and told["paste"]["note"] == PLACE.way("paste").note
    assert told["paste"]["found"][0] == "Found 2 assignments with a due date."
    assert told["paste"]["found"][1] == "Add them ends “Check it for me”: Noir forgets the sign-in it kept and stops checking. What is listed is then only what you paste."
    assert told["paste"]["call"] == ["paste_list", "gradescope", "BIO 201", len(PASTE), "canvas", False]  # read only: nothing ends until Add them
    assert told["signOutNo"] == {"calls": 0, "asked": {"title": "Sign out of Gradescope?", "yes": "Sign out", "danger": True,
                                                       "text": "Noir forgets the sign-in it kept and stops checking, and what it read is no longer listed. Nothing changes at Gradescope."}}
    assert told["signOut"]["calls"] == [["disconnect", "gradescope"]] and told["signOut"]["card"]["status"] == ["status off", "Not connected"] and told["signOut"]["card"]["buttons"] == OFFERED


# ---------------------------------------------------------------- what is new


def test_what_was_first_listed_since_yesterday_is_said_first_on_home_and_marked_on_its_row(played):
    told = played["fresh"]
    seen = clock(NOW + timedelta(hours=3))
    assert told["home"]["summary"][1].startswith("New on Gradescope since yesterday: Problem set 12 and Problem set 11. ")  # the one Canvas has too is told as Gradescope's news
    for panel, course in ((told["home"], "Math for engineers · "), (told["course"], "")):
        new = [one for one in panel["rows"] if any(tag == ["due-tag new", "New"] for tag in one["tags"])]
        assert [one["title"] for one in new] == ["Problem set 12"]
        (one,) = new
        assert one["tags"] == [["due-tag new", "New"], ["due-tag", "Not handed in"], ["due-tag from", "Gradescope"]]  # New comes first
        assert one["sub"].startswith(course) and one["sub"].endswith(f" · first seen today {seen}")
        assert one["tick"] == ["false", "Mark it done, in Noir only"] and one["buttons"] == ["Start on it", "Open", "Ignore"]
    assert told["course"]["title"] == "Due in Math for engineers" and {one["title"] for one in told["course"]["rows"]} >= {"Problem set 9", "Problem set 12"}  # under the user's own course
    assert told["opened"] == [["open_link", f"{BASE}/courses/102"]]  # its course's own page: never a submission


def test_done_is_the_users_own_word_on_a_checked_thing_and_ends_its_being_news(played):
    told = played["fresh"]
    assert told["ticked"]["calls"] == [["mark_done", "gradescope:math240:problem set 12", True]]
    assert told["ticked"]["row"]["tags"] == [["due-tag ok", "Done"], ["due-tag from", "Gradescope"]] and told["ticked"]["row"]["tick"] == ["true", "Take the Done tick off"]
    assert "first seen" not in told["ticked"]["row"]["sub"]
    home = {one["title"]: one for one in told["home"]["rows"]}
    assert home["Quiz 5"]["tick"] is None and home["Field notes"]["tick"] is None  # Gradescope says they are handed in: nothing to tick
    assert home["Pre-lab questions 4"]["tick"] == ["false", "Mark it done, in Noir only"]  # not handed in by Gradescope's word alone, which can't know of paper


def test_two_days_on_it_is_no_longer_news_and_before_anything_was_posted_nothing_is(played):
    told = played["fresh"]
    assert not told["later"]["summary"][1].startswith("New") and told["later"]["tags"] == []  # with nothing read again: the page's clock alone
    assert not told["nothingNew"]["summary"][1].startswith("New") and told["nothingNew"]["tags"] == []
    assert all(one.get("first", "") == "" for one in played["told"]["matched"]["due"]["items"])


def test_new_is_only_what_is_still_to_do_and_was_first_seen_since_yesterday(played):
    seen = played["fresh"]["seen"]
    hour, day = NOW.astimezone() + timedelta(hours=1), NOW.astimezone() - timedelta(days=1)
    assert seen["today"] == f"{'today' if hour.date() == NOW.astimezone().date() else 'yesterday'} {clock(NOW)}"
    assert seen["yesterday"] == f"yesterday {clock(day)}" and seen["never"] == ""
    # First seen now and to do; handed in; ticked; never marked; no moment; three days ago; a calendar event; this time yesterday.
    assert seen["isNew"] == [True, False, False, False, False, False, False, True]
    assert seen["news"] == [["New on Gradescope since yesterday: A, B, C and 2 more.", "New since yesterday: F."]]  # by place, three by name


# ---------------------------------------------------------------- when the checking has stopped


def test_a_place_that_wants_a_sign_in_again_says_so_on_its_card_and_on_home_with_the_way_to_it(played):
    told = played["troubled"]["out"]
    last = clock(NOW + timedelta(hours=3))
    card = told["card"]
    assert card["status"] == ["status wait", "Needs your sign-in"] and card["buttons"] == [["Sign in again", "btn primary", "on"], *CHECKED[1:]]
    ((cls, said),) = card["quiet"]
    assert cls == "part-quiet bad" and said.startswith(f"{gradescope.SIGN_IN_AGAIN} What is listed is from the last good check, ") and said.endswith(f"{last}.")
    assert card["facts"][3][0] == "Last checked" and "next check" not in card["facts"][3][1] and card["facts"][3][1].endswith(f"{last} · 2 courses, 8 assignments")
    assert len(card["lists"]) == 2 and told["atOpen"] == [["connections"], ["check_connections"]]  # nothing pressed: not asked again as the window opens
    # Home says it too, over a list that is still there, with the way to sign in.
    (trouble,) = told["home"]["troubles"]
    assert trouble["text"].startswith(f"{gradescope.SIGN_IN_AGAIN} This is what was read ") and trouble["buttons"] == ["Sign in again"]
    assert len(told["home"]["rows"]) >= 6 and any(tag[1] == "Gradescope" for one in told["home"]["rows"] for tag in one["tags"])
    assert told["fromHome"]["calls"] == [["sign_in_place", "gradescope"]] and told["fromHome"]["toast"] == IN_THE_WINDOW
    waiting = told["fromHome"]["card"]
    assert waiting["status"] == ["status wait", "Waiting for your sign-in"] and waiting["notices"] == [f"{SHEET.waiting} What is connected stays as it is until you have."]
    assert waiting["buttons"] == [*WAITING, *CHECKED[1:]] and len(waiting["lists"]) == 2
    assert told["back"] == {"toast": "Gradescope is connected.", "status": ["status go", "Checking for you"], "troubles": []}
    assert played["troubled"]["noWindow"] == "There is no window to sign in to Gradescope in here."  # the app's side's own reason


def test_a_place_that_turned_noir_away_says_it_stopped_and_only_the_user_asking_tries_again(played):
    told = played["troubled"]["stopped"]
    assert told["card"]["status"] == ["status wait", "Stopped"] and told["card"]["buttons"] == CHECKED
    ((cls, said),) = told["card"]["quiet"]
    assert cls == "part-quiet bad" and said.startswith(f"{gradescope.TURNED_AWAY} What is listed is from the last good check, ")
    assert "doesn't try to get past" in said and "next check" not in told["card"]["facts"][3][1]
    (trouble,) = told["home"]
    assert trouble["text"].startswith(gradescope.TURNED_AWAY) and trouble["buttons"] == ["Check now"]  # the sentence names it, so Home has it
    assert told["atOpen"] == [["connections"], ["check_connections"]]
    assert told["fromHome"] == ["check_connections", True, "gradescope"] and told["asked"] == ["check_connections", True, "gradescope"] and told["after"] == ["status go", "Checking for you"]


def test_a_course_that_could_not_be_read_a_sign_in_not_taken_and_a_pasted_list_each_say_what_they_are(played):
    told = played["troubled"]
    assert told["unread"] == [["BIO 201", "4 assignments · couldn't be read this time"], ["MATH 240", "4 assignments"]]
    failed = told["failed"]
    assert failed["status"] == ["status off", "Not connected"] and ["part-quiet bad", NOT_TAKEN.format(name="Gradescope")] in failed["quiet"]
    assert failed["buttons"] == OFFERED and len(failed["ways"]) == 2  # and both ways are offered again
    pasted = told["pasted"]["card"]
    assert pasted["status"] == ["status go", "1 course added"] and pasted["quiet"][-1] == ["part-quiet", f"Check it for me: {WAY.about}"]  # the other way, still theirs to choose
    assert pasted["buttons"] == [["Paste again", "btn small", "on"], ["Remove", "btn small", "on"], ["Paste a course's list", "btn", "on"], ["Sign in to Gradescope", "btn", "on"]]
    assert pasted["lists"] == [{"name": "BIO 201", "said": f"2 assignments · pasted {clock(NOW)}", "goes": None, "options": None, "value": None, "title": "", "buttons": ["Paste again", "Remove"]}]
    assert told["pasted"]["sheet"] == SHEET.title  # it says everything first, from here too
    # And that it takes the pasted list's place, before it does.
    assert told["pasted"]["takes"] == [["part-quiet", "This takes the place of the list you pasted for BIO 201. A Done tick stays with its assignment where Gradescope lists it under the same name and due date."]]
    assert told["pasted"]["gaveUp"] == [] and told["pasted"]["signedIn"] == ["Gradescope is connected."]  # said when the sign-in connected it, never when the wait was given up
    waiting = told["pasted"]["waiting"]
    assert waiting["status"] == ["status wait", "Waiting for your sign-in"] and waiting["notices"] == [f"{SHEET.waiting} What is connected stays as it is until you have."]
    assert waiting["buttons"][-2:] == WAITING and waiting["lists"] == pasted["lists"]  # the pasted list is as it was while the window waits


# ---------------------------------------------------------------- the scripts themselves


def test_the_page_draws_a_window_sign_in_from_what_it_is_told_and_holds_nothing_of_it():
    page = (WEB / "connections.js").read_text(encoding="utf-8")
    for word in ("gradescope", "canvas", "panopto"):
        assert word not in page.lower()  # no place by name: the card, the sheet and the wait are the declaration's
    assert "agreed: true" in page and page.count("agreed") == 1  # said only by the sheet's own button, after the tick
    assert "!tick.checked" in page and "localStorage" not in page and "cookie" not in page.lower() and "document." not in page
    # Asked for only where that place's own button was pressed: its card's Check now and its line on Home. Read again reads them all, asking about none.
    assert page.count("check_connections(true, place)") == 1 and "check_connections(true)" not in page and page.count("check(one.key)") == 2 and "check(true)" not in page
    assert ".opened" in page and "done.open " not in page and "window.open" not in page  # an address is never the page's to open


def test_the_stylesheet_has_what_the_new_parts_are_drawn_with():
    styles = (WEB / "noir.css").read_text(encoding="utf-8")
    for name in (".conn-ways", ".conn-way", ".conn-way-name", ".conn-weigh", ".conn-goes", ".due-tag.new", ".check-line"):
        assert name in styles, name
