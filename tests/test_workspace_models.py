"""What an agent runs on, in the window (the school pilot, step 2): the plans under Connections,
"Runs on" on an agent's form, and where a result was written. The page's own scripts are played
with Node by workspace_models.js, told what the engine itself says: the plans' listings are made
by concierge.plans.Plans and a run's events by the real Runtime, each with a company's app played
by a stand-in. Where Node isn't installed these tests are skipped."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from concierge import plans, usage
from concierge.accounts import CLAUDE_CODE, CODEX
from concierge.connections import Connections
from concierge.execution import NO, YES, Runtime
from concierge.ui import workspace
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_execution import Model, Web
from tests.test_plan_runs import on_plan
from tests.test_plans import GPT, App, Apps, codex
from tests.test_task_material import note

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_models.js")
WEB = PLAY.parent.parent / "concierge" / "ui" / "workspace" / "web"
KEY = f"{CODEX}:{GPT}"
ON = {"name": "GPT Made-up", "plan": "your ChatGPT plan", "company": "OpenAI"}
LIMIT = "You've hit your usage limit"


def heard_from(tmp_path, played):
    """The engine's own events for a task of an agent that runs on the plan, its app played."""
    there = plans.Plans(Apps(), tmp_path / "used.json", popen=played)
    there.use(CODEX, True)
    heard = []
    Runtime(heard.append, ollama=Model(), look_up=None, web_allowed=lambda: True, web=Web(), plans=there).work(
        on_plan(model=KEY, resources=[note("Draft", "The introduction is far too long.")]))
    return heard


@pytest.fixture(scope="module")
def told(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("models")
    with pytest.MonkeyPatch.context() as patch:  # what is counted here is kept apart, as conftest keeps each test's
        patch.setattr(usage, "usage_path", lambda: tmp_path / "usage.json")
        patch.setattr(usage, "_memory", None)
        patch.setattr(plans, "record_sent", lambda *told: None)
        on = plans.Plans(Apps(), tmp_path / "on.json")
        on.use(CODEX, True)
        listings = {"not_installed": plans.Plans(Apps(installed=()), tmp_path / "a.json").listing(),
                    "signed_out": plans.Plans(Apps(signed_in=()), tmp_path / "b.json").listing(),
                    "off": plans.Plans(Apps(), tmp_path / "c.json").listing(),
                    "practice": plans.Plans(practice=True).listing()}
        events = {"finished": heard_from(tmp_path, App(codex("Tighter now.", read=13482, written=393))),
                  "failed": heard_from(tmp_path, App([{"type": "turn.failed", "error": {"message": json.dumps({"error": {"message": LIMIT}})}}]))}
        usage.record_limits(CODEX, [{"id": "five_hour", "used": 0.25, "resets_at": 4102444800}])
        listings["on"] = on.listing()
    return {"listings": listings, "events": events, "key": KEY, "on": ON, "connections": Connections(practice=True).listing()}


@pytest.fixture(scope="module")
def played(told, tmp_path_factory):
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    path = tmp_path_factory.mktemp("models-told") / "told.json"
    path.write_text(json.dumps(told, default=str), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(path)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# ---------------------------------------------------------------- under Connections


def cards(page):
    return {card["name"]: card for card in page["cards"]}


def test_the_page_lists_this_computer_and_then_each_plan_as_the_engine_says_it_stands(played):
    for name in ("not_installed", "signed_out", "off", "on", "practice"):
        page = played["pages"][name]
        # Asked for once, without asking the apps again, and nothing of a plan is drawn before the answer.
        assert page["calls"] == [["models", False]] and page["first"]["cards"] == []
        assert page["groups"] == ["Where your work lives", "What your agents run on"]
        assert [card["name"] for card in page["cards"]] == ["Canvas", "Panopto", "Gradescope", "This computer", "Your ChatGPT plan", "Your Claude plan"]
        here = cards(page)["This computer"]
        assert here["facts"] == {"Leaves this computer": "Nothing but the words of a web search", "Used by": "Writer, Research Analyst, Web Scout"} and here["buttons"] == []
    at = lambda name: cards(played["pages"][name])["Your ChatGPT plan"]  # noqa: E731
    assert at("not_installed")["status"] == ["status off", "Codex isn't installed"] and at("not_installed")["buttons"] == [["Get Codex", "on"], ["Look again", "on"]]
    assert at("signed_out")["status"] == ["status off", "Not signed in"] and at("signed_out")["buttons"] == [["Sign in", "on"], ["Look again", "on"]]
    assert at("signed_out")["quiet"] == ["Signing in is done in Codex itself, at OpenAI's own page. Noir never sees your sign-in and keeps none."]
    assert at("off")["status"] == ["status off", "Signed in · off"] and at("off")["buttons"] == [["Use it for agents", "on"], ["Look again", "on"]]
    assert at("off")["facts"]["Offers"] == "GPT Made-up" and "Used by" not in at("off")["facts"]
    on = at("on")
    assert on["status"] == ["status go", "On"] and on["buttons"] == [["Look again", "on"], ["Stop using it", "on"]]
    assert on["facts"]["Through"] == "Codex, OpenAI's own app" and on["facts"]["Used by"].startswith("No agent yet.")
    # What it used today and how full it is are the app's own numbers, as the engine kept them.
    assert on["facts"]["Used today"] == "13,875 tokens, by Codex's own count" and on["facts"]["Its limits"] == "Next 5 hours 25% used"
    # What leaves is said on every card of a plan, whatever its state, in the engine's own sentence.
    for name in ("not_installed", "signed_out", "off", "on"):
        assert at(name)["facts"]["Leaves this computer"] == plans.LEAVES.format(company="OpenAI", app="Codex")


def test_a_practice_run_says_so_and_offers_no_sign_in_and_a_page_outside_the_app_draws_nothing(played):
    practice = played["pages"]["practice"]
    assert plans.PRACTICE in " ".join(practice["notices"])
    assert cards(practice)["Your Claude plan"]["buttons"] == [["Sign in", "off"], ["Look again", "on"]]
    assert played["pages"]["outside"] == {"groups": [], "notices": [], "cards": []}


def test_the_page_knows_no_plan_or_company_by_name():
    # Which plans there are is the engine's to say (plans.py, accounts.py): the page draws what it is told.
    for name in ("models.js", "forms.js", "blocks.js", "review.js", "brief.js", "connections.js", "inspector.js", "store.js"):
        text = (WEB / name).read_text(encoding="utf-8").lower()
        for word in ("chatgpt", "claude", "codex", "openai", "anthropic", "gpt-"):
            assert word not in text, (name, word)


def test_signing_in_opens_the_companys_own_app_and_the_apps_are_asked_again_when_the_window_is_come_back_to(played):
    went = played["signingIn"]
    # A sign-in that could not be opened is said, and nothing else happens.
    assert went["refused"] == {"toasts": ["Codex isn't installed yet."], "calls": [["models", False], ["sign_in_plan", "codex"]]}
    # Opened: the page is told nothing of the sign-in, and the plan still reads as not signed in.
    assert went["opened"]["toasts"] == ["Codex's own sign-in has opened in a window of its own. Noir sees none of it."]
    assert went["opened"]["status"] == ["status off", "Not signed in"]
    # Coming back to the window asks the apps again, once however often the window is come back to.
    assert went["back"]["calls"][3:] == [["models", True]]
    assert went["back"]["card"]["status"] == ["status off", "Signed in · off"] and went["back"]["card"]["buttons"][0] == ["Use it for agents", "on"]
    assert went["looked"] == ["models", True]  # and "Look again" asks them by hand


def test_a_plan_is_switched_on_only_after_a_yes_that_says_what_leaves_and_no_agent_is_changed_by_it(played):
    went = played["signingIn"]
    asked = went["declined"]["asked"][0]
    assert asked["title"] == "Use Your ChatGPT plan for agents?" and "sent to OpenAI, through Codex" in asked["text"]
    assert asked["text"].startswith("Nothing changes for any agent yet.") and went["declined"]["calls"] == []
    assert went["used"]["calls"] == [["use_plan", "codex", True]] and went["used"]["card"]["status"] == ["status go", "On"]
    assert went["used"]["agents"] == [{"model": "local", "on": "none"}] * 3


def test_stopping_a_plan_asks_first_names_who_runs_on_it_and_leaves_them_as_they_are_set(played):
    went = played["stopping"]
    assert went["before"] == [["Canvas", None], ["Panopto", None], ["Gradescope", None], ["This computer", "Research Analyst, Web Scout"], ["Your ChatGPT plan", "Writer"], ["Your Claude plan", None]]
    assert went["asked"] == [{"title": "Stop using Your ChatGPT plan?", "yes": "Stop using it", "danger": True,
                              "text": "Writer is set to run on it. Its tasks won't start until you set it to something else: nothing is run on another model instead. "
                                      "Nobody is signed out of Codex."}]
    assert went["declined"] == {"calls": [], "status": ["status go", "On"]}  # a no changes nothing
    assert went["calls"] == [["use_plan", "codex", False]] and went["after"] == ["status off", "Signed in · off"]
    # Nothing switches by itself: the agent is still set to the plan, and its task says why it can't start and what to do.
    assert went["agent"] == {"model": KEY, "on": ON}
    why = "Your ChatGPT plan is switched off under Connections."
    assert went["startRow"] == f"Start {why} Put that right under Connections, or set Writer to this computer on its form."
    assert went["start"] == [["Start", "off", why]]


# ---------------------------------------------------------------- an agent's form


LOCAL = ["local", "This computer", "The built-in model."]
STAYS = "Nothing leaves this computer but the words of a web search, where it makes one."
PLAN = [KEY, "GPT Made-up", "Your ChatGPT plan. Its answers are written at OpenAI."]


def test_runs_on_is_asked_on_the_form_itself_and_offers_only_this_computer_and_plans_that_are_on(played):
    form = played["form"]
    # A field of the form, not an advanced setting; "Auto", which did nothing, is not offered.
    assert form["before"]["labels"].index("Runs on") < form["before"]["labels"].index("Standing instructions")
    assert form["before"]["options"] == [LOCAL] and form["before"]["value"] == "local"
    # The plans arrive after the form was opened: the choice is drawn again with them, and what was picked stays.
    assert form["known"] == {"options": [LOCAL, PLAN], "value": "local", "says": STAYS}
    # With no plan on, only this computer, and the way to a plan is said.
    assert form["off"]["options"] == [LOCAL] and form["off"]["says"].endswith("switch the plan on under Connections.")


def test_choosing_a_plan_says_it_is_the_yes_for_every_task_of_that_agent_and_keeps_who_the_model_is(played):
    form = played["form"]
    assert form["chosen"] == ("Choosing this is your yes for every task of this agent: the task and what goes with it are sent to OpenAI through your ChatGPT plan, "
                              "with no question each time. Searching and reading pages are done on this computer; for a web search, the notes made of those pages go with the task.")
    assert form["made"] == {"model": KEY, "on": ON} and form["label"] == "GPT Made-up · your ChatGPT plan" and form["again"] == KEY
    # Set back to this computer: who the plan's model was goes with it, in the store and on the disk.
    assert form["backToLocal"] == "Nothing leaves this computer." and form["local"] == {"model": "local", "on": "none"} and form["kept"] is True


def test_an_agent_set_to_a_plan_that_cant_be_used_keeps_its_setting_and_the_form_says_why(played):
    stale = played["form"]["stale"]
    assert stale["options"] == [LOCAL, [KEY, "GPT Made-up", "Can't be used now. Your ChatGPT plan is switched off under Connections."]] and stale["value"] == KEY
    assert stale["says"] == ("Your ChatGPT plan is switched off under Connections. Its tasks won't start until that is put right, or until it is set to this computer. "
                             "Nothing is run on another model instead.")
    assert played["form"]["staleSaved"] == {"model": KEY, "on": ON}  # saving the form changes nothing unasked


# ---------------------------------------------------------------- a task of such an agent


def test_what_an_agent_runs_on_is_read_in_one_place_and_auto_reads_as_this_computer(played):
    on = played["running"]["runsOn"]
    here = {"plan": False, "key": "local", "label": "On this computer"}
    assert on["local"] == here and on["auto"] == here and on["nobody"] == here
    assert on["plan"] == {"plan": True, "key": KEY, "name": "GPT Made-up", "through": "your ChatGPT plan", "company": "OpenAI", "label": "GPT Made-up · your ChatGPT plan"}
    assert on["bare"]["plan"] is True and on["bare"]["label"] == "gpt-made-up"  # a key with nothing kept beside it still reads as a plan
    assert played["running"]["leaves"] == ["The task and what goes with it, to OpenAI through your ChatGPT plan", "The words of a web search"]
    # A workspace saved while "Auto" was offered starts on this computer, and says nothing of a plan.
    assert played["running"]["auto"] == {"runsOn": here, "startRow": "Start", "brief": "auto"}


def test_where_the_answer_will_be_written_is_said_beside_start_and_the_brief_holds_only_which_model(played):
    went = played["running"]
    assert went["startRow"].strip() == "Start Its answer is written at OpenAI, through your ChatGPT plan" and went["start"] == [["Start", "on"]]
    assert went["brief"]["model"] == KEY and set(went["brief"]) == {"name", "role", "instructions", "capabilities", "execution", "model"}


def test_a_result_says_who_wrote_it_and_what_was_sent_as_the_engine_wrote_it_down(played, told):
    went = played["running"]
    finished = told["events"]["finished"][-1]
    assert finished["type"] == "Finished" and finished["plan"]["sent"] == ["the task, and who the agent is", "Draft"]
    assert went["run"] == {"state": "review", "model": "GPT Made-up", "plan": finished["plan"]}
    review = " ".join(went["review"].split())
    assert "Sent to OpenAI the task, and who the agent is Draft Codex read 13,482 tokens and wrote 393, by its own count." in review
    # How long it took is said between the two only when it comes to a tenth of a second: on a busy computer the made-up run did
    # (22 December 2026), and this line failed once in the whole suite. Who wrote it is what is held here.
    assert re.search(r"GPT Made-up( · [\d.]+ s)? · wrote through your ChatGPT plan", review) and "on this computer" not in review
    assert "Writing the answer at OpenAI: GPT Made-up, through your ChatGPT plan" in review  # the engine's own step, in the trail
    # What the plan used today is the engine's count: asked for again once after a run the plan wrote, however often the page is drawn.
    assert went["askedAfterARun"] == [["models", False]]
    # Saved and opened again, all of it is there; nothing of a plan is kept but which model, who it is, and what the engine said was sent.
    assert went["reopened"] == {"agent": {"model": KEY, "on": ON}, "plan": finished["plan"], "label": "GPT Made-up · your ChatGPT plan"}
    kept = json.loads(went["kept"])
    assert [one.get("on") for one in kept["agents"]] == [ON, None, None] and "plans" not in kept


def test_a_plan_that_would_not_answer_fails_the_task_and_this_computer_is_offered_never_taken(played, told):
    went = played["failing"]
    failed = told["events"]["failed"][-1]
    assert failed["type"] == "Failed" and failed["cause"] == "plan" and LIMIT in failed["text"] and failed["text"].endswith("Nothing was run on another model instead.")
    assert went["run"]["state"] == "failed" and went["run"]["cause"] == "plan" and went["run"]["error"] == failed["text"] and LIMIT in went["run"]["said"]
    assert [label.strip() for label in went["offered"]] == ["Try again", "Run it on this computer"]
    # Asked first, in words that say it is for every task from now on; a no changes nothing and starts nothing.
    asked = went["declined"]["asked"][0]
    assert asked["title"] == "Set Writer to this computer?" and "for every task, until you choose otherwise on its form" in asked["text"]
    assert went["declined"]["agent"] == {"model": KEY, "on": ON} and went["declined"]["briefs"] == 1
    # A yes sets the agent to this computer and starts the task again there.
    assert went["taken"] == {"agent": {"model": "local", "on": "none"}, "briefs": [KEY, "local"]}
    # A failure that is not the plan's own offers no such thing.
    assert [label.strip() for label in went["otherFailure"]] == ["Try again"]


def test_the_page_has_models_before_what_draws_with_it_and_keeps_no_clock_of_its_own():
    page = (WEB / "index.html").read_text(encoding="utf-8")
    assert page.index('src="models.js"') < page.index('src="connections.js"') < page.index('src="app.js"')
    assert page.index('src="kit.js"') < page.index('src="models.js"') and page.index('src="store.js"') < page.index('src="models.js"')
    text = (WEB / "models.js").read_text(encoding="utf-8")
    assert "setInterval" not in text and "setTimeout" not in text and ".status =" not in text and "heard(" not in text.replace("heard: take", "")


# ---------------------------------------------------------------- the app's side


def test_a_window_given_no_plans_has_a_practice_runs_and_starts_no_app(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    bridge = Bridge(SavedWorkspace(None))
    told = bridge.models()
    assert told["practice"] is True and told["note"] == plans.PRACTICE and [plan["id"] for plan in told["plans"]] == [CODEX, CLAUDE_CODE]
    assert bridge.models(True) == told
    assert bridge.sign_in_plan(CODEX) == {"ok": False, "why": plans.PRACTICE} and bridge.get_plan(CLAUDE_CODE) == {"ok": False, "why": plans.PRACTICE}
    assert [plan["used"] for plan in bridge.use_plan(CODEX, False)["plans"]] == [False, False]
    assert list(tmp_path.iterdir()) == []  # nothing kept


def test_the_window_asks_noirs_own_plans_and_is_never_told_a_sign_in(tmp_path):
    apps = Apps(signed_in=(CODEX,))
    there = plans.Plans(apps, tmp_path / "plans.json")
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"), plans=there)
    first = bridge.models()
    assert first == there.listing() and [(plan["id"], plan["signed_in"], plan["used"]) for plan in first["plans"]] == [(CODEX, True, False), (CLAUDE_CODE, False, False)]
    assert bridge.sign_in_plan(CLAUDE_CODE) == {"ok": True, "why": ""} and bridge.get_plan(CLAUDE_CODE) == {"ok": True, "why": ""}
    assert apps.asked == [("sign in", CLAUDE_CODE), ("get", CLAUDE_CODE)]
    apps.refuses = True
    assert bridge.sign_in_plan(CODEX) == {"ok": False, "why": "Codex isn't installed yet."}
    assert bridge.sign_in_plan("somewhere") == {"ok": False, "why": plans.NOT_KNOWN.format(key="somewhere")}
    on = bridge.use_plan(CODEX, True)
    assert [plan["used"] for plan in on["plans"]] == [True, False] and json.loads((tmp_path / "plans.json").read_text(encoding="utf-8")) == {"used": [CODEX]}
    # What a page is told of a plan: whether its app is installed and signed in, never a sign-in, a token or where the app keeps them.
    assert set(on["plans"][0]) == {"id", "name", "plan", "app", "company", "installed", "signed_in", "used", "models", "leaves", "sign_in", "today", "limits"}
    assert not (tmp_path / "workspace.json").exists()  # and nothing of a plan is the workspace's


def brief_for(model, capabilities=("text",), **more):
    return {"agent": {"name": "Reader", "role": "", "instructions": "", "capabilities": list(capabilities), "execution": "auto", "model": model},
            "task": {"title": "Sum this up.", "notes": ""}, "resources": [note("Draft", "The introduction is far too long.")], **more}


def test_while_a_task_is_written_the_window_is_told_who_would_write_it_or_why_the_plan_cant(tmp_path):
    there = plans.Plans(Apps(), tmp_path / "plans.json")
    bridge = Bridge(SavedWorkspace(None), plans=there)
    # The plan is off: the agent is said not to be able to, with the plan's own reason, and nothing is said to be written anywhere.
    off = bridge.fit([brief_for(KEY)])[0]
    assert off["fit"] == NO and off["why"] == off["line"] == there.state(KEY)["why"] and "writes" not in off
    there.use(CODEX, True)
    on, here, auto = bridge.fit([brief_for(KEY), brief_for("local"), brief_for("auto")])
    assert on["fit"] == YES and on["writes"] == {"name": "GPT Made-up", "plan": "your ChatGPT plan", "company": "OpenAI"}
    assert here["fit"] == YES and "writes" not in here and "writes" not in auto
    # A task the agent can't do anyway keeps its own reason: the plan is not asked about.
    cant = bridge.fit([brief_for(KEY, capabilities=("documents",))])[0]
    assert cant["fit"] == NO and "writes" not in cant and cant["why"] != there.state(KEY)["why"]


def test_the_real_window_is_given_noirs_own_plans_and_the_runtime_the_same_ones():
    text = Path(workspace.__file__).read_text(encoding="utf-8")
    real = text[text.index("    if not args.practice:"):]
    assert "bridge._plans = Plans()" in real and "Runtime(bridge._tell, plans=bridge._plans)" in real
    assert text.count("Plans()") == 1  # only there: a practice run and every test start no company's app
