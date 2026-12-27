"""How the user writes, in the window (25 December 2026), to the four pictures the user said "Build it" to: Settings' line, picking
work of their own, the blind choice between two drafts, the page that shows what was learned, and what a draft says of it.

The page's own scripts, app.js included, are played with Node by workspace_writing.js. The app's side answers with what the real
concierge/writing.py said for the same made-up student, the listing is the practice Connections' and the draft's events the real
engine's. Where Node isn't installed those tests are skipped."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from concierge.connections import Connections
from concierge.connections.canvas import TYPED_TOO
from tests.test_drafting import VOICE, drafted, lectures
from tests.test_drafting import asked as a_draft
from tests.test_plan_runs import ABOUT
from tests.test_task_material import note
from tests.test_workspace_drafts import strip
from tests.test_writing import AGAIN, BUS, MOREOVER, OFFERED, TREES, WATCH, change, made

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_writing.js")
WEB = Path(__file__).parent.parent / "concierge" / "ui" / "workspace" / "web"
PAIR = {"ok": True, "why": "", "pair": "abc123", "title": "Discussion 6", "own": False, "plan": "your ChatGPT plan", "first": "I'm for it.\n\nMostly.", "second": "The fee is justified."}


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    root = tmp_path_factory.mktemp("writing")
    listing = Connections(practice=True).connect("canvas", "own", {"address": "canvas.school.test", "agreed": True})["listing"]
    essay = next(one for one in listing["due"]["items"] if one["title"] == "Essay draft")
    grew = json.loads(json.dumps(listing))
    next(one for one in grew["connections"] if one["key"] == "canvas")["state"]["grew"] = {"says": TYPED_TOO["grew"], "go": TYPED_TOO["grow"], "quiet": True}
    typed = [{**one, "id": f"canvas:assignment:{at}"} for at, one in enumerate(OFFERED[:2], 13)]
    mine = made(source=[*typed, {"id": essay["id"], "title": essay["title"], "course": essay["course"], "when": "2026-12-20", "text": WATCH, "asks": "", "place": "Canvas"}])
    offers = mine.offers()
    told = {"nothing": mine.listing(), "practice": {**mine.listing(), "practice": True}}
    mine.take([{"id": one["id"]} for one in offers[:2]] + [{"name": "Essay 1", "text": WATCH, "from": "file"}])
    told["picked"] = mine.listing()
    told["without"], told["cant"] = {**told["picked"], "chose": "without"}, {**told["picked"], "chose": "cant"}
    mine.use_pieces()
    mine.learn([change("v1/0", *MOREOVER), change("v2/0", *AGAIN, draft="d2", title="Reading response 2")],
               [{"id": "r1", "draft": "d1", "title": "x", "says": "keep it shorter"}, {"id": "r2", "draft": "d2", "title": "y", "says": "keep it shorter"}])
    told["full"] = {**mine.listing(), "chose": "with"}
    told["off"] = mine.use(False)
    _, _, events = drafted(a_draft([note("Instructions", "In 200 words, say what you think."), lectures(root)], draft={"title": "Discussion 6", "voice": VOICE}))
    play = root / "play.json"
    play.write_text(json.dumps({"listing": listing, "grew": grew, "says": TYPED_TOO["grew"], "offers": offers, "told": told, "pair": PAIR, "long": BUS, "events": strip(events), "fresh": "Essay draft",
                                "freshId": essay["id"], "about": ABOUT, "here": {"here": True, "why": "", "keep": None, "starts": False}}), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# ---------------------------------------------------------------- picking work of their own


def test_settings_leads_with_it_and_says_noir_doesnt_know_yet(played):
    first = played["first"]
    assert first["order"][0] == "How you write" and first["section"] == {"says": ["Noir doesn't know how you write yet, so drafts sound like the AI.", "It learns from work you pick, and from what you change in its drafts."],
                                                                         "buttons": ["Show Noir how"]}


def test_the_sheet_lists_what_they_typed_with_nothing_ticked_and_says_what_leaves(played):
    sheet = played["sheet"]
    assert sheet["title"] == "Which of these did you write yourself?" and sheet["groups"] == ["You typed these at Canvas"]
    assert [(one["name"], one["n"], one["on"]) for one in sheet["rows"]] == [("Discussion 3 URBS 205", f"{len(BUS.split())} words", False), ("Discussion 5 URBS 205", f"{len(TREES.split())} words", False),
                                                                             ("Essay draft ENGL 110", f"{len(WATCH.split())} words", False)]
    assert sheet["rows"][0]["says"].startswith("I take the 44") and sheet["foot"] == [{"label": "Cancel"}, {"label": "Use these", "off": True}]
    assert sheet["note"] == ("Up to 3 of the ones you tick go to OpenAI with each post or essay Noir drafts. First it drafts one thing twice, so you can say which sounds like you: 2 calls on your ChatGPT plan.")
    assert sheet["offers"] == [[TYPED_TOO["grew"], ["List them"]]] and played["homeQuiet"] is False and played["card"] == [[TYPED_TOO["grew"], ["List them"]]]  # said here and on the place's card, never on Home
    assert played["ticked"][1] == {"label": "Use this one", "off": False}


def test_files_and_pasted_text_are_added_ticked_and_a_scrap_is_refused(played):
    assert played["short"] == {"toasts": ["Noir needs at least 40 words to see how you write."], "rows": 3}
    added = played["added"]
    assert added["groups"] == ["You typed these at Canvas", "You added these"] and [(one["name"], one["on"]) for one in added["rows"][3:]] == [("My post", True), ("Essay 1", True)]
    assert added["toasts"] == ["Noir can't read any words in photo.png."] and added["foot"][1]["label"] == "Use these 3"
    agreed = played["agreed"]
    assert agreed["keys"] == ["canvas"] and agreed["offers"] == 0 and agreed["asked"] >= 2 and agreed["rows"] == 5 and agreed["toasts"] == ["Canvas is being read again. What you typed there shows under How you write, in a minute or so."]


def test_what_was_picked_is_kept_then_two_drafts_are_written_and_chosen_between_blind(played):
    assert played["refusedTake"] == {"toasts": ["Noir keeps at most 12 pieces."], "open": True}
    assert played["took"]["picked"] == [{"id": "canvas:assignment:13"}, {"name": "My post", "text": BUS, "from": "pasted"}, {"name": "Essay 1", "text": "An essay of mine.", "from": "file"}]
    assert played["took"]["sheets"] == [["Which of these did you write yourself?", False], ["Which one sounds more like you?", True]]
    assert "Noir is answering one thing twice at OpenAI" in played["writing"]["body"] and played["writing"]["foot"] == [{"label": "Stop", "off": False}] and played["writing"]["model"] == [{"model": ABOUT["key"]}]
    pair = played["pair"]
    assert pair["columns"] == ["FirstI'm for it.Mostly.This one sounds like me", "SecondThe fee is justified.This one sounds like me"] and pair["foot"] == [{"label": "I can't tell", "off": False}]
    assert pair["body"][0] == "Noir answered Discussion 6 twice: once with the work you picked, once without. It won't say which is which until you choose."
    assert pair["body"][-1] == "If you pick the one without your work, Noir says so and leaves it off. This took 2 calls on your ChatGPT plan."
    chose = played["chose"]
    assert chose == {"asked": [{"pair": "abc123", "pick": "second"}], "toasts": [chose["toasts"][0]], "route": "writing", "open": False, "stops": 0}


def test_each_way_the_choice_can_go_is_said_as_it_is(played):
    said = played["trouble"]
    assert said["with"]["toasts"] == ["That's the one with your work. Drafts will follow it."] and said["without"]["toasts"] == ["That's the one without your work, so Noir leaves it off."]
    assert said["cant"]["toasts"] == ["Then Noir leaves your work off. You can still switch it on."] and said["cant"]["chose"] == [{"pair": "abc123", "pick": ""}]
    assert "used up for now" in said["said"]["body"] and said["said"]["foot"] == [{"label": "Close", "off": False}] and said["said"]["open"] is False and said["said"]["chose"] == []
    assert said["stopped"] == {"stops": 1, "open": False, "chose": 0, "toasts": []}  # closed while they were being written: ended, and nothing said of it


# ---------------------------------------------------------------- what was learned


def test_the_page_shows_what_was_learned_and_the_way_to_take_each_off(played):
    page = played["page"]
    assert page["title"] == "How you write" and page["back"] == ["Settings"] and page["use"] == [True] and page["off"] == [] and page["notice"] == []
    assert page["rows"][:2] == [["Leave out “moreover” and “crucial”", "Not me", "You took them out twice: Discussion 6, Reading response 2"], ["“Keep it shorter”", "Not me", "You told Noir this on 2 drafts"]]
    assert page["rows"][2] == ["I take the 44 to campus most days, so the bus lane reading hit close to home. Honestly I didn't expect the numbers to be that good.", "Take it off", f"Discussion 3, URBS 205 · {len(BUS.split())} words"]
    assert len(page["rows"]) == 5 and page["quotes"] == 3 and page["rows"][4][2] == f"Essay 1 · {len(WATCH.split())} words"
    assert "These go to OpenAI with each post or essay Noir drafts. Problem sets get only the list above." in page["fine"] and "Kept on this computer. It leaves only with a draft you ask for." in page["fine"]
    assert page["foot"] == ["Compare two drafts again", "Forget all of it"]
    acts = played["acts"]
    assert acts["refuse"] == [{"keys": ["out:moreover", "out:crucial"]}] and acts["drop"][0]["id"] and acts["use"] == [{"on": False}]
    assert acts["forgot"] == [0, 1] and acts["asks"] == ["Forget how you write?"] * 2  # a no forgets nothing
    assert played["lit"] == "settings"


def test_picked_work_that_isnt_used_says_why_and_the_ways_on(played):
    waits = played["waits"]
    assert waits["picked"]["page"]["off"] == [["Not used yet. First see two drafts, one made with these and one without, and say which sounds like you.", ["Compare two drafts", "Use them anyway"]]]
    assert waits["without"]["page"]["off"] == [["You picked the draft made without these, so Noir leaves them off.", ["Compare two again", "Use them anyway"]]] and waits["anyway"] == 1
    assert waits["cant"]["page"]["off"][0][0] == "You couldn't tell the two drafts apart, so Noir leaves these off."
    assert waits["picked"]["section"] == {"says": ["Noir has 3 things you wrote.", "The work you picked isn't used yet."], "buttons": ["See what Noir learned"]}
    assert waits["off"]["section"]["says"] == ["Noir has 3 things you wrote and 2 changes you keep making.", "It is switched off, so drafts don't follow it."] and waits["off"]["page"]["use"] == [False]
    assert waits["practice"]["page"]["notice"] and waits["nothing"]["page"]["rows"] == [] and waits["nothing"]["page"]["foot"] == []


def test_with_nobody_writing_on_a_plan_nothing_is_compared_and_that_is_said(played):
    none = played["noPlan"]
    assert none["page"]["off"][0][1] == ["Use them anyway"] and none["note"] == "No agent of yours writes on one of your plans yet, so nothing leaves this computer."
    assert none["took"] == {"toasts": ["Kept. They go with drafts once an agent of yours writes on one of your plans."], "compares": 0, "route": "writing"}


# ---------------------------------------------------------------- on a draft


def test_the_question_before_a_draft_says_what_goes_along_and_the_draft_says_what_it_went_by(played):
    assert "So that it sounds like you, the changes you keep making go along, and with a post or an essay up to 3 things you wrote." in played["question"]
    assert played["brief"]["title"] == "Essay draft" and played["brief"]["course"] == "ENGL 110" and "voice" not in played["brief"]  # the app's side puts that in, never the page
    assert played["draft"]["foot"] == ["Written to sound like you, from 2 things you wrote and 1 change you keep making. How you write"]
    assert played["toPage"] == "writing" and played["draft"]["picked"] == []


def test_a_change_is_handed_over_as_it_was_and_what_it_taught_is_said_under_it(played):
    [one] = played["edited"]["sent"]["changes"]
    assert one["title"] == "Essay draft" and one["after"] == "In my own words now." and one["before"].startswith("Peak-day demand") and "say what you think" in one["asks"] and one["pasted"] is False
    assert played["edited"]["picked"] == [["Noir picked this up: you took out “moreover” and “crucial” again, so they stay out of your drafts.", ["Not me"]]] and played["notMe"] == [{"keys": ["out:moreover", "out:crucial"]}]
    [again] = played["again"]["changes"]
    assert again["id"] == one["id"] and again["before"] == one["before"] and again["after"] == "In my own words now, and more." and again["pasted"] is False  # a word or two pasted is no pasted text
    [pasted] = played["pasted"]["changes"]
    assert pasted["pasted"] is True and re.fullmatch(r"[\w-]+/0", one["id"])
    # The real reader on what the page really sent: twice, and it is a habit made by the second change.
    mine = made()
    mine.learn([{**one, "before": MOREOVER[0], "after": MOREOVER[1]}])
    [row] = mine.learn([{**one, "id": "other/0", "draft": "other", "before": AGAIN[0], "after": AGAIN[1]}])["habits"]
    assert row["at"] == "other/0"


def test_what_they_ask_to_have_changed_is_handed_over_and_opened_again_every_change_goes_once(played):
    [asked] = played["sentBack"]["sent"]["notes"]
    assert asked["says"] == "Keep it shorter" and asked["title"] == "Essay draft" and played["sentBack"]["brief"]["before"][0]["by"] == "changed" and played["sentBack"]["sent"]["changes"] == []
    [sent] = played["reopened"]["sent"]
    assert [one["after"] for one in sent["changes"]] == ["In my own words now, and more again."] and [one["says"] for one in sent["notes"]] == ["Keep it shorter"]
    assert played["reopened"]["picked"] == 0


def test_what_noir_wrote_with_them_is_no_sample_and_their_own_words_changed_again_are_no_change_to_a_draft_of_noirs(played):
    assert played["drafted"] and not any(one.startswith("Essay draft") for one in played["drafted"])
    [sent] = played["reopened"]["sent"]
    assert [one["id"] for one in played["third"]["changes"]] == [one["id"] for one in sent["changes"]]  # not the user's own part, changed once more
    assert [one["id"] for one in played["third"]["notes"]] == [one["id"] for one in sent["notes"]] and len(sent["notes"]) == 1  # not a note about another task


def test_the_page_names_no_place_plan_or_company_and_draws_what_the_pictures_drew():
    page = (WEB / "writing.js").read_text(encoding="utf-8")
    assert not re.search(r"canvas|gradescope|panopto|anthropic|claude|openai|chatgpt", page, re.I) and "setInterval" not in page and "innerHTML" not in page
    styles = (WEB / "noir.css").read_text(encoding="utf-8")
    for name in ("own-row", "own-group", "own-pair", "learn", "picked", "own-foot", "own-off", "own-paste"):
        assert f".{name} " in styles, name
