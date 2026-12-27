"""A place the user signs in to at the place itself, and that hands a task something to work
from, in the window: the Connections page (the form that says what to make at the place, the
card that waits for the browser and says what came of it) and the Brief ("From <place>": the
place's own list, one thing fetched when it is picked, and what the engine is then handed).

The page's own scripts are played with Node by workspace_panopto.js on listings and answers
the real engine made, with Panopto played by a stand-in and the browser by a request to this
computer; where Node isn't installed those tests are skipped, and the ones about the app's
side and the scripts' own text still run."""

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from concierge.connections import CATALOG, Connections, MemoryKeys, panopto
from concierge.connections.shape import SECRET
from concierge.ui import workspace
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_panopto import BASE, CLIENT_ID, CLIENT_SECRET, GUEST, L8, L9, TYPED, Home, free_port

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_panopto.js")
WEB = Path(workspace.__file__).parent / "web"
PLACE = CATALOG["panopto"]
WAY = PLACE.way("client")
LABELLED = [one.label if at == 0 else f"{at + 1}. Paste the {one.label}" for at, one in enumerate(WAY.settings)]  # the steps of making it are numbered, the making itself first
AT = "13:05"  # when it was connected or read, by the stand-in clock in workspace_panopto.js
WAITING = "Waiting for you to sign in to Panopto in your browser."
ADDERS = ["Choose files", "Choose a folder", "From this Space", "Paste text"]
LABELS = [PLACE.gives.listed, PLACE.gives.paste]


def local(listing):
    """When a place was connected or read is set to a moment of this computer's own clock, so the page's words are the same in any time zone."""
    at = datetime(2026, 12, 20, 13, 5).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for one in listing["connections"]:
        for slot in ("since", "checked"):
            if one["state"].get(slot):
                one["state"][slot] = at
    for source in listing["due"]["sources"]:
        source["checked"] = at
    return listing


@pytest.fixture(scope="module")
def told(tmp_path_factory):
    """What the page is told, made by the real engine: Panopto is a stand-in, the browser a request to this computer."""
    tmp = tmp_path_factory.mktemp("panopto")
    out = {"name": "Panopto", "typed": {"address": "school.panopto.test", "client": CLIENT_ID, "secret": CLIENT_SECRET}, "link": f"{BASE}/Panopto/Pages/Viewer.aspx?id={L8}"}
    with pytest.MonkeyPatch.context() as patch:
        port = free_port()
        patch.setattr(panopto, "PORT", port)
        home = Home(tmp)
        out["before"] = home.places.listing()
        out["refusedWhy"] = home.places.connect("panopto", "client", dict(TYPED, address="not an address"))["why"]
        _, state = home.begin()
        out["waiting"] = home.places.listing()
        home.places._answered("panopto", {"error": "unauthorized_client"})  # sent back with an error, and without this sign-in's mark
        out["sentBack"] = home.places.listing()
        home.come_back(port, state, more="&error=access_denied")
        out["failed"] = home.places.listing()
        home.places.stop_connecting("panopto")
        home.sign_in(port)
        out["connected"] = local(home.places.listing())
        out["material"] = home.places.material("panopto")
        out["fetched"] = home.places.fetch("panopto", L9)
        out["second"] = home.places.fetch("panopto", out["link"])
        out["noCaptions"] = home.places.fetch("panopto", GUEST)
        home.door.good.clear()
        home.door.renewing = "gone"
        out["cannotList"] = home.places.material("panopto")
        out["signedOut"] = local(home.places.listing())
        home.places.sign_in("panopto")
        out["signingAgain"] = local(home.places.listing())
        home.places.stop()
    practice = Connections(practice=True)
    # Canvas by its calendar link: a place that knows what is due and hands a task nothing.
    out["onlyDue"] = local(practice.connect("canvas", "feed", {"link": "https://canvas.school.test/feeds/calendars/user_made_up.ics"})["listing"])
    out["both"] = local(practice.connect("panopto", "client", dict(TYPED))["listing"])
    out["practice"] = practice.fetch("panopto", practice.material("panopto")["items"][0]["id"])
    return out


@pytest.fixture(scope="module")
def played(told, tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    path = tmp_path_factory.mktemp("play") / "told.json"
    path.write_text(json.dumps(told), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(path)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def facts(card):
    return dict(map(tuple, card["facts"]))


# ---------------------------------------------------------------- what the engine tells the page


def test_the_page_is_told_how_a_sign_in_stands_and_never_its_address_or_a_secret(told):
    def state(name):
        return next(one for one in told[name]["connections"] if one["key"] == "panopto")["state"]

    assert state("before")["connected"] is False and state("before")["signing"] is None and state("before")["gives"] is False
    assert state("waiting")["connected"] is False and state("waiting")["signing"] == {"way": "client", "waiting": True, "why": ""}
    assert state("failed")["signing"] == {"way": "client", "waiting": False, "why": f"Panopto didn't sign you in. Nothing was kept. {panopto.PUTS_RIGHT}"}
    back = state("sentBack")["signing"]
    assert set(back) == {"way", "waiting", "why", "back"} and back["waiting"] is True and "Server-side Web Application" in back["back"]
    assert state("connected")["connected"] is True and state("connected")["gives"] is True and state("connected")["due"] is False and state("connected")["signs_in"] is True
    assert state("signedOut")["error"] == panopto.SIGN_IN_AGAIN and state("signedOut")["connected"] is True and state("signedOut")["signing"] is None
    assert state("signingAgain")["signing"]["waiting"] is True and state("signingAgain")["connected"] is True
    for name in ("before", "waiting", "sentBack", "failed", "connected", "signedOut", "signingAgain", "both", "material", "fetched", "second", "noCaptions"):
        text = json.dumps(told[name])
        assert CLIENT_SECRET not in text and "oauth2" not in text and "made-up-pass" not in text and "made-up-renewing" not in text and "state=" not in text, name
    # What a place hands a task is declared, so the page needs no word of its own for it.
    declared = next(one for one in told["connected"]["connections"] if one["key"] == "panopto")
    assert declared["gives"] == {"what": "Captions", "listed": PLACE.gives.listed, "paste": PLACE.gives.paste, "placeholder": PLACE.gives.placeholder,
                                 "grouped": "Panopto folder", "follows": PLACE.gives.follows, "finds": PLACE.gives.finds, "find": PLACE.gives.find}
    assert told["both"]["due"]["sources"] and [one["key"] for one in told["both"]["due"]["sources"]] == ["canvas"]


# ---------------------------------------------------------------- the Connections page


def test_the_form_is_the_places_own_declaration_and_says_what_to_make_there_above_the_box_that_needs_it(played):
    form = played["signingIn"]["form"]
    assert form["title"] == WAY.title == "Read my lectures from Panopto" and form["picker"] == 0 and form["actions"] == [["Cancel", ""], ["Sign in to Panopto", "primary"]]
    assert [(field["label"], field["hint"], field["placeholder"]) for field in form["fields"]] == [(label, setting.where, setting.placeholder) for label, setting in zip(LABELLED, WAY.settings, strict=True)]
    # Only the secret is typed into a box that hides it and that the browser is told not to remember.
    assert [(field["type"], field["autocomplete"], field["value"]) for field in form["fields"]] == [("text", "", ""), ("text", "", ""), ("password", "off", "")]
    client = WAY.settings[1]
    assert form["make"] == [{"words": [f"1. {client.before}"], "copy": [[label, value, "Copy", f"Copy “{value}”"] for label, value in client.copy]}]
    assert form["order"] == [WAY.settings[0].label, "conn-make", *LABELLED[1:], "conn-finds", "conn-told", "part-quiet"]  # what pressing it also does is said before what is read
    assert form["told"] == [["Noir reads", WAY.reads], ["Leaves this computer", PLACE.leaves]] and form["quiet"] == [["part-quiet", WAY.note]]


def test_each_value_to_type_at_the_place_is_copied_by_its_own_button(played):
    copied = played["signingIn"]["copied"]
    assert copied["values"] == [value for _, value in WAY.settings[1].copy]
    assert copied["toasts"] == ["Copied."] * 3 + ["It couldn't be copied. Select the text and copy it."]  # a clipboard that refuses is said


def test_what_is_refused_before_anything_opens_is_said_in_the_form_which_stays(played, told):
    refused = played["signingIn"]["refused"]
    assert refused == {"closes": False, "quiet": [["part-quiet", WAY.note], ["part-quiet bad", told["refusedWhy"]]], "toasts": [], "card": ["status off", "Not connected"]}
    assert told["refusedWhy"] == panopto.NOT_AN_ADDRESS


def test_once_the_sign_in_is_open_the_form_closes_and_the_card_waits(played):
    taken = played["signingIn"]["taken"]
    assert taken["closes"] is True and taken["toasts"] == ["Sign in to Panopto in your browser. Noir carries on by itself."]
    # What was typed went to the app's side in the one call that hands it over.
    assert taken["calls"][-1] == ["connect", "panopto", "client", {"address": "school.panopto.test", "client": CLIENT_ID, "secret": CLIENT_SECRET}] and len(taken["calls"]) == 2
    card = taken["card"]
    assert card["status"] == ["status wait", "Waiting for your sign-in"] and card["notices"] == [f"{WAITING} Nothing is kept until you have."]
    assert card["buttons"] == [["Open the sign-in again", "on"], ["Stop waiting", "on"]] and card["bad"] == []  # and no second way to start one
    assert played["signingIn"]["before"]["buttons"] == [["Connect Panopto", "on"]] and played["signingIn"]["duePanel"] is None and played["signingIn"]["dueCount"] is None


def test_the_sign_in_can_be_opened_again_from_the_card_and_a_browser_that_would_not_open_is_said(played):
    again = played["signingIn"]["again"]
    assert again["calls"] == [["sign_in_place", "panopto"]] * 3
    assert again["toasts"] == ["Sign in to Panopto in your browser.", "Your browser didn't open.", "Something of Noir's own."]
    assert played["comingToNothing"]["noBrowser"] == ["Your browser didn't open. Press Open the sign-in again on Panopto's card."]


def test_when_the_browser_has_come_back_the_card_is_connected_and_it_is_said_once(played):
    back = played["signingIn"]["cameBack"]
    assert back["toasts"] == ["Panopto is connected."] and back["drewAgain"] == 2  # told twice, drawn twice, said once
    card = back["card"]
    assert card["status"] == ["status go", "Connected"] and card["bad"] == [] and card["notices"] == []
    assert facts(card) == {"Connected by": "API client · school.panopto.test", "Noir reads": WAY.reads, "Leaves this computer": PLACE.leaves, "Connected": AT,
                           "For a task": "Captions: add them with “From Panopto” when you give an agent work."}
    # It has no dates: nothing to read again, nothing read behind the page, and nothing said to be due.
    assert card["buttons"] == [["Stop reading lectures", "on"], ["Change", "on"], ["Disconnect", "on"]] and back["checked"] == 0 and back["duePanel"] is None and back["dueCount"] is None


def test_changing_it_fills_in_what_is_no_secret_and_never_the_secret(played):
    change = played["signingIn"]["change"]
    assert [(field["label"], field["value"]) for field in change["fields"]] == [(WAY.settings[0].label, "school.panopto.test"), (LABELLED[1], CLIENT_ID), (LABELLED[2], "")]
    assert change["actions"][1] == ["Sign in to Panopto", "primary"] and played["signingIn"]["secretSeen"] is False


def test_disconnecting_asks_first(played):
    gone = played["signingIn"]["disconnect"]
    assert gone["asked"] == [{"title": "Disconnect Panopto?", "yes": "Disconnect", "danger": True,
                              "text": "Noir forgets what it was given for it, and what it read from it is no longer listed. Nothing changes at the place itself."}]
    assert gone["calls"] == [["disconnect", "panopto"]] and gone["card"]["status"] == ["status off", "Not connected"]


def test_a_sign_in_that_came_to_nothing_says_why_on_the_card_with_the_way_to_try_again(played):
    went = played["comingToNothing"]
    # A window opened while a sign-in waits shows the wait, and reads nothing behind it.
    assert went["opened"]["card"]["status"] == ["status wait", "Waiting for your sign-in"] and went["opened"]["checked"] == 0
    failed = went["failed"]["card"]
    assert failed["status"] == ["status off", "Not connected"] and failed["bad"] == [f"Panopto didn't sign you in. Nothing was kept. {panopto.PUTS_RIGHT}"] and failed["notices"] == []
    assert failed["buttons"] == [["Connect Panopto", "on"]] and went["failed"]["toasts"] == []  # never said to be connected
    # Come back with something else while Noir waits: still waiting, with the same two buttons, and what to check in the app's side's words.
    sent = went["sentBack"]
    assert sent["card"]["status"] == ["status wait", "Waiting for your sign-in"] and sent["card"]["notices"] == [f"{WAITING} Nothing is kept until you have."] and sent["toasts"] == []
    assert sent["card"]["bad"] == [f"Panopto sent your browser back without signing you in. {panopto.PUTS_RIGHT} To type anything again, press Stop waiting first."]
    assert sent["card"]["buttons"] == went["opened"]["card"]["buttons"] == [["Open the sign-in again", "on"], ["Stop waiting", "on"]] and went["opened"]["card"]["bad"] == []
    stopped = went["stopped"]
    assert stopped["calls"] == [["stop_connecting", "panopto"]] and stopped["card"]["buttons"] == [["Connect Panopto", "on"]] and stopped["card"]["notices"] == [] and stopped["toasts"] == []


def test_a_sign_in_the_place_no_longer_takes_is_said_on_the_card_with_its_own_sign_in_again(played):
    out = played["signedOut"]
    card = out["card"]
    assert card["status"] == ["status wait", "Needs your sign-in"] and card["bad"] == [panopto.SIGN_IN_AGAIN]
    assert card["buttons"] == [["Sign in again", "on"], ["Change", "on"], ["Disconnect", "on"]] and facts(card)["Connected by"] == "API client · school.panopto.test"
    again = out["again"]
    assert again["calls"] == [["sign_in_place", "panopto"]] and again["toasts"] == ["Sign in to Panopto in your browser."]
    # While it waits, what was connected is said to stay, and the one sign-in is not offered twice.
    assert again["card"]["status"] == ["status wait", "Waiting for your sign-in"] and again["card"]["notices"] == [f"{WAITING} What is connected stays as it is until you have."]
    assert again["card"]["buttons"] == [["Open the sign-in again", "on"], ["Stop waiting", "on"], ["Change", "on"], ["Disconnect", "on"]]
    assert out["back"]["card"]["status"] == ["status go", "Connected"] and out["back"]["card"]["bad"] == [] and out["back"]["toasts"] == ["Panopto is connected."]


def test_beside_a_place_that_knows_what_is_due_this_one_is_no_source_of_it(played):
    both = played["signedOut"]["both"]
    assert both["source"] == f"Canvas · read {AT}" and both["checks"] == 1
    assert both["cards"] == [["Canvas", "Connected", ["Read again", "Change", "Disconnect"]], ["Panopto", "Connected", ["See them", "Choose a folder", "Choose", "Look now", "Stop reading lectures", "Change", "Disconnect"]],
                             ["Gradescope", "Not connected", ["Sign in to Gradescope", "Paste a course's list"]]]


# ---------------------------------------------------------------- the Brief


def test_a_connected_place_that_hands_tasks_something_is_offered_by_its_name_and_asked_nothing_yet(played):
    went = played["fromAPlace"]
    assert went["adders"] == ADDERS + ["From Panopto"] and went["asksNothingYet"] == [["connections"]]
    assert went["notConnected"] == ADDERS and went["onlyDue"] == ADDERS  # not connected; or a place that hands tasks nothing
    assert went["outside"] == ["From this Space", "Paste text"]


def test_its_list_is_asked_for_when_it_is_opened_and_shown_as_the_place_gave_it(played, told):
    went = played["fromAPlace"]
    link = {"placeholder": PLACE.gives.placeholder, "value": "", "type": "text"}
    assert went["asking"] == {"panel": {"labels": LABELS, "items": [], "quiet": ["Asking Panopto…"], "bad": [], "link": link, "buttons": [["Add", "on"], ["Cancel", "on"]]}, "adders": None}
    assert went["listed"]["calls"] == [["material", "panopto"]]
    assert went["listed"]["panel"] == {"labels": LABELS, "quiet": [], "bad": [], "link": link, "buttons": [["Add", "on"], ["Cancel", "on"]],
                                       "items": [[one["name"], f"day({one['when']}) · {one['minutes']} min", "on", one["folder"]] for one in told["material"]["items"]]}
    assert [one["name"] for one in told["material"]["items"]] == ["Lecture 9: Water supply networks", "Lecture 8: Pumps / head loss?", "Guest talk: Site visit briefing"]


def test_one_is_fetched_when_it_is_picked_and_nothing_else_can_be_picked_meanwhile(played, told):
    went = played["fromAPlace"]
    busy = went["fetching"]
    assert busy["panel"]["quiet"] == ["Fetching it from Panopto…"] and {item[2] for item in busy["panel"]["items"]} == {"off"}
    assert busy["panel"]["buttons"] == [["Add", "off"], ["Cancel", "on"]] and busy["second"] == "off" and busy["add"] == "off" and busy["asked"] == 1
    picked = went["picked"]
    assert picked["calls"] == [["fetch_material", "panopto", L9]] and picked["panel"] is None and picked["adders"] == ADDERS + ["From Panopto"] and picked["toasts"] == []
    assert picked["rows"] == [["Lecture 9: Water supply networks", "Captions from Panopto · 50 min · 32 words. Read just now and kept on this computer. It will be added to this Space."]]
    assert went["fromPlace"] == {"source": "place", "name": "Lecture 9: Water supply networks", "from": "Panopto", "what": "Captions", "words": 32, "minutes": 50, "kind": "file",
                                 "where": told["fetched"]["path"]}
    assert went["twice"] == {"rows": 1, "toasts": ["That is already here."]}


def test_one_the_place_cannot_hand_over_is_said_in_the_list_which_stays(played, told):
    refused = played["fromAPlace"]["refused"]
    why = "“Guest talk: Site visit briefing” has no captions in Panopto, so there are no words to read."
    assert told["noCaptions"] == {"ok": False, "why": why} and refused["panel"]["bad"] == [why] and refused["rows"] == 1
    assert len(refused["panel"]["items"]) == 3 and {item[2] for item in refused["panel"]["items"]} == {"on"}


def test_a_pasted_link_is_handed_over_as_typed_by_add_or_by_enter_alone(played, told):
    went = played["fromAPlace"]
    assert went["empty"] == {"asked": 0, "focused": 1}  # an empty box asks nothing
    pasted = went["pasted"]
    assert pasted["calls"] == [["fetch_material", "panopto", told["link"]]] and pasted["prevented"] == 1 and pasted["panel"] is None
    assert pasted["rows"][1] == ["Lecture 8: Pumps / head loss?", "Captions from Panopto · 48 min · 32 words. Read just now and kept on this computer. It will be added to this Space."]
    assert went["cancelled"] == {"panel": None, "adders": 5} and went["pasting"] == {"panel": None, "box": 1}


def test_what_was_fetched_becomes_a_file_of_the_space_and_the_engine_is_handed_its_place(played, told):
    given = played["fromAPlace"]["given"]
    files = [{"name": "Lecture 9: Water supply networks", "kind": "file", "where": told["fetched"]["path"]},
             {"name": "Lecture 8: Pumps / head loss?", "kind": "file", "where": told["second"]["path"]}]
    assert given["closed"] is True and given["task"] is True and given["resources"] == files and given["saved"] is False
    assert given["sent"] == [{**one, "allowed": True} for one in files]
    for one in files:  # each is a captions file in Noir's own folder
        assert Path(one["where"]).parent.name == "panopto" and Path(one["where"]).parent.parent.name == "fetched" and Path(one["where"]).suffix == ".srt"


def test_a_place_that_cannot_list_or_lists_nothing_says_so_and_still_takes_a_link(played):
    went = played["fromAPlace"]
    assert went["cannotList"]["bad"] == [panopto.SIGN_IN_AGAIN] and went["cannotList"]["items"] == [] and went["cannotList"]["buttons"] == [["Add", "on"], ["Cancel", "on"]]
    assert went["listsNothing"]["quiet"] == ["Panopto lists nothing yet."] and went["listsNothing"]["bad"] == [] and went["listsNothing"]["labels"] == LABELS
    assert went["closedMeanwhile"] == {"closed": True}  # an answer that comes after the Brief was closed is nobody's


def test_in_a_practice_run_what_is_fetched_is_words_kept_as_a_note(played, told):
    practice = played["fromAPlace"]["practice"]
    assert told["practice"]["kind"] == "note" and "path" not in told["practice"]
    assert practice["rows"] == [["Lecture 9: Water supply networks", "Captions from Panopto · 50 min · 64 words. It will be kept as a note in this Space."]]
    assert practice["material"]["kind"] == "note" and practice["material"]["where"] == told["practice"]["text"].strip() and practice["material"]["source"] == "place"


# ---------------------------------------------------------------- the scripts' own text, and the app's side


def test_the_pages_know_no_place_by_name_and_keep_nothing_of_one():
    brief, giving, page = ((WEB / name).read_text(encoding="utf-8") for name in ("brief.js", "giving.js", "connections.js"))
    for text in (brief, giving, page.replace("window.noir.lectures", "")):  # (the part of the page that draws what such a place keeps goes by that name)
        assert not re.search(r"canvas|panopto|instructure|gradescope|caption|lecture", text, re.I)  # a place, and what it gives, are its declaration
    assert not re.search(r"localStorage|sessionStorage|document\.cookie|indexedDB", brief + giving)
    # Of a place, the Brief asks the app's side three things and nothing else.
    assert set(re.findall(r"api\(?\)?\.(connections|material|fetch_material|connect|disconnect|sign_in_place|stop_connecting|check_connections)\b", brief)) == {"connections", "material", "fetch_material"}
    # What is typed into the form is read out of the boxes only inside the call that hands it over, and the sign-in's address is never the page's.
    # (Twice: the form, and the sheet on which a way says what it is before it opens anything.)
    assert page.count(".value]") == 2 and "done.open" not in page.replace("done.opened", "") and 'setting.kind === "secret"' in page and SECRET == "secret"


def test_the_stylesheet_has_what_the_form_and_the_list_are_drawn_with():
    css = (WEB / "noir.css").read_text(encoding="utf-8")
    for name in (".conn-make", ".conn-copy", ".place-row", ".place-item", ".place-when", ".place-link"):
        assert name in css, name
    assert "var(--raise)" not in css  # a colour the stylesheet doesn't have


def test_a_window_given_no_connections_plays_a_made_up_place_and_fetches_and_keeps_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    opened = []
    monkeypatch.setattr("webbrowser.open", lambda address: opened.append(address) or True)
    bridge = Bridge(SavedWorkspace(None))
    done = bridge.connect("panopto", "client", {"address": "anything.panopto.test", "client": "anything", "secret": "anything"})
    assert done["ok"] is True and "waiting" not in done and "opened" not in done and opened == []  # no browser, no sign-in
    listed = bridge.material("panopto")
    assert listed["ok"] is True and len(listed["items"]) == 3
    got = bridge.fetch_material("panopto", listed["items"][0]["id"])
    assert got["ok"] is True and got["kind"] == "note" and got["from"] == "Panopto" and got["what"] == "Captions"
    assert bridge.fetch_material("panopto", listed["items"][2]["id"])["ok"] is False
    assert isinstance(bridge._connections._keys, MemoryKeys) and list(tmp_path.iterdir()) == []
