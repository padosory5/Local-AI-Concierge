"""Reviewing a result, and a task that waits for the user: a task waiting for a yes is
never said to be running or done, every version of a result is kept, a result is read
beside what it was made from, and its sources can be opened.

The page's data scripts are played with Node by workspace_review.js; where Node isn't
installed those tests are skipped, and the ones about this side still run."""

import json
import re
import shutil
import subprocess
import webbrowser
from pathlib import Path

import pytest

from concierge.execution import FINISHED
from concierge.ui import workspace
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_execution import Model, brief, ended, started

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("workspace_review.js")
WEB = workspace.PAGES


@pytest.fixture(scope="module")
def played():
    if not NODE:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    done = subprocess.run([NODE, str(PLAY)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# ------------------------------------------------------------ a task that waits for the user


def test_a_task_waiting_for_a_yes_is_never_said_to_be_running_or_done(played):
    at = played["asking"]
    assert at["asked"]["shown"] == "asking" and at["asked"]["agent"] == "review"
    # Its stage in the lifecycle is untouched: only what is said about it changes.
    assert at["asked"]["kept"] == "running"
    for moment in at.values():
        assert moment["shown"] in {"assigned", "running", "asking", "stopping", "queued", "review"}
    # Nothing is approved before there is a result, whatever is pressed.
    assert at["approvedTooSoon"] == at["asked"]


def test_the_question_can_be_answered_wherever_it_is_listed(played):
    needs = played["asking"]["asked"]["needs"]
    assert needs == [{"kind": "asking", "why": "Search the web for this?", "yes": "Search", "no": "Cancel", "run": True}]  # the engine's own words and answers
    assert played["answers"] == [False, True]


def test_a_no_ends_it_without_ever_calling_it_working(played):
    at = played["asking"]
    assert at["saidNo"] == {"shown": "stopping", "kept": "running", "agent": "idle", "needs": []}
    assert at["stopped"] == {"shown": "assigned", "kept": "assigned", "agent": "idle", "needs": []}  # as it was before Start


def test_a_yes_is_work_and_waiting_for_the_model_is_said_as_that(played):
    at = played["asking"]
    assert at["saidYes"]["shown"] == "running" and at["saidYes"]["agent"] == "working"
    assert at["queued"]["shown"] == "queued" and at["queued"]["agent"] == "waiting"
    assert at["working"]["shown"] == "running"
    assert at["finished"]["shown"] == "review" and at["finished"]["needs"] == [{"kind": "review", "why": "Ready for your review", "run": False}]
    assert played["stats"]["review"] == 1 and played["stats"]["completed"] == 0  # finished is not approved, and Home says both


# ------------------------------------------------------------ the review


def test_a_result_is_read_beside_what_it_was_asked_and_made_from(played):
    assert played["review"]["none"] is None  # nothing to review before there is a result
    first = played["review"]["first"]
    assert first["status"] == "review" and first["can"] == {"approve": True, "sendBack": True}
    assert first["material"] == [{"name": "Sample introduction", "kind": "note", "text": first["compare"][0]["text"], "sample": True}]
    assert first["way"] == "text" and first["steps"] == ["Read the note Sample introduction", "Writing the answer"]
    # One text went in and one came out, so the two can be set side by side.
    assert [(one["key"], one["label"]) for one in first["compare"]] == [("original", "Sample introduction")]


def test_sent_back_the_earlier_version_is_kept_and_the_note_goes_with_the_next(played):
    review = played["review"]
    assert review["emptyNote"] == {"ok": False, "why": "Say what should be different."} and review["sent"] == {"ok": True}
    # The engine gets both: the note, and the version's own words (its `answer`, since R1), with no reason for sending none.
    assert review["brief"] == {"note": "Keep the word wonder.", "before": "Are standing desks worth the hype?"}
    # While it is written again, the old version stays and nothing can be approved.
    assert review["rewriting"]["going"] is True and review["rewriting"]["can"] == {"approve": False, "sendBack": False}
    assert review["rewriting"]["text"] == "Are standing desks worth the hype?"
    second = review["second"]
    assert [(one["number"], one["text"], one["state"], one["latest"]) for one in second["versions"]] == [
        (1, "Are standing desks worth the hype?", "earlier", False), (2, "Ever wonder if standing desks are worth the hype?", "review", True)]
    assert second["versions"][0]["sentBack"] == "Keep the word wonder." and second["versions"][1]["asked"] == "Keep the word wonder."
    assert second["number"] == 2 and second["can"] == {"approve": True, "sendBack": True}
    assert [one["key"] for one in second["compare"]] == ["original", "previous"] and second["compare"][1]["text"] == "Are standing desks worth the hype?"
    # The first can be read again as it was, and nothing is decided from it.
    assert review["readingTheFirst"] == {"number": 1, "text": "Are standing desks worth the hype?", "can": {"approve": False, "sendBack": False}, "sentBack": "Keep the word wonder."}


def test_approving_completes_the_task_and_keeps_every_version(played):
    done = played["review"]["approved"]
    assert done["status"] == "completed" and done["state"] == "approved" and done["can"] == {"approve": False, "sendBack": False}
    assert [one["state"] for one in done["versions"]] == ["earlier", "approved"]
    assert played["review"]["outputs"] == ["Ever wonder if standing desks are worth the hype?"]  # the Space shows the newest, once


def test_a_rewrite_that_is_stopped_leaves_the_version_that_was_there_to_review(played):
    stopped = played["stoppedRewrite"]
    assert stopped["during"] == {"status": "running", "state": "earlier"}
    assert stopped["status"] == "review" and stopped["versions"] == [["First.", "review"]] and stopped["can"] == {"approve": True, "sendBack": True}


def test_words_are_laid_out_as_paragraphs_and_lists_and_never_as_markup(played):
    assert [one["type"] for one in played["blocks"]] == ["p", "ol", "ul", "h", "p"]
    assert played["blocks"][1]["items"] == ["One", "Two"] and played["blocks"][2]["items"] == ["dot", "star"]
    assert played["blocks"][4]["text"] == "Last <b>line</b>."  # kept as the words they are


def test_code_and_tables_are_drawn_as_they_are_handed_in(played):
    drawn = played["drawn"]
    assert drawn["blocks"] == [["p", "So:"], ["pre", "# the root\nd = (x**2 + y**2)**0.5"], ["table", [["t", "$/h"], ["1", "a | b"]]], ["p", "|x - 3| < 2 and so |x|"], ["p", "Done."]]
    # A star each side of a word slants it, and a product's or a formula's star stays a star.
    assert played["slanted"] == ["<Example>: 5 * 3 * 2 = 30", "2*x*3 and *p = *q", "$x^*$ and $y^*$", "(<see page 4>)", "a* b*", "a*b* c", "bold and <both ways>.", "*p*"]
    assert played["stars"] == [["both", True], [" and a***b***c", False]]  # as they are handed in
    assert [(one["text"], one["bold"], one.get("code", False)) for one in drawn["inline"]] == [("Use ", False, False), ("x**2", False, True), (" and ", False, False), ("that", True, False), (", not x**2 + y**2.", False, False)]
    assert drawn["lead"] == "```py\n# a note\nx = 1\n```\nThat is all."
    assert played["inline"] == [{"text": "plain ", "bold": False}, {"text": "bold", "bold": True}, {"text": " <i>not html</i>", "bold": False}]
    for name in ("review.js", "reading.js"):
        assert "innerHTML" not in (WEB / name).read_text(encoding="utf-8"), name


def test_before_and_after_marks_what_went_and_what_is_new(played):
    marks = played["diff"]
    assert [(run["text"].strip(), run["changed"]) for run in marks["before"]] == [("the", False), ("quick", True), ("brown fox", False), ("jumps", True)]
    assert [(run["text"].strip(), run["changed"]) for run in marks["after"]] == [("the", False), ("slow", True), ("brown fox", False), ("leaps high", True)]
    assert (marks["kept"], marks["gone"], marks["added"]) == (3, 2, 3)
    assert "".join(run["text"] for run in marks["after"]) == "the slow brown fox leaps high"  # nothing is lost in the marking
    assert played["diffTooLong"] is None and played["diffEmpty"] is None  # then the two are shown unmarked


def test_a_source_says_how_it_can_be_opened(played):
    # One saved before the engine said whether a page was read: the page then claims neither.
    assert played["webSources"] == [{"title": "Desk Review", "where": "https://example.org/desks", "excerpt": "", "web": True, "note": "", "read": None, "open": {"kind": "link", "target": "https://example.org/desks"}}]
    kept_before, from_folder = played["fileSources"]
    assert kept_before["open"] is None  # a result saved before this keeps its sources, without a way to open them
    assert from_folder["open"] == {"kind": "file", "target": "C:/Studies/b.txt"} and from_folder["excerpt"] == "Stood more. A lot."


# ------------------------------------------------------------ this side


def test_only_a_web_address_is_opened_in_the_browser(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr(webbrowser, "open", lambda address: opened.append(address) or True)
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"))
    assert bridge.open_link("https://example.org/desks?a=1") is True
    for not_one in ("", None, "file:///C:/Windows/system32/cmd.exe", "javascript:alert(1)", "C:/Windows/notepad.exe", "https://example.org/a b", "mailto:someone@example.org"):
        assert bridge.open_link(not_one) is False
    assert opened == ["https://example.org/desks?a=1"]


def test_only_a_document_that_is_there_is_opened(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr("os.startfile", lambda place: opened.append(place), raising=False)
    monkeypatch.setattr(subprocess, "Popen", lambda args, **more: opened.append(args[-1]))
    (tmp_path / "study.txt").write_text("words", encoding="utf-8")
    (tmp_path / "run.bat").write_text("echo", encoding="utf-8")
    (tmp_path / "page.html").write_text("<script></script>", encoding="utf-8")
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"))
    assert bridge.open_file(str(tmp_path / "study.txt")) is True
    for not_one in (str(tmp_path / "run.bat"), str(tmp_path / "page.html"), str(tmp_path / "gone.txt"), str(tmp_path), "", None):
        assert bridge.open_file(not_one) is False
    assert opened == [str(tmp_path / "study.txt")]


def test_the_engine_says_what_it_read_and_where_each_source_is(tmp_path):
    # A text task: the note as it was read goes with the result.
    runtime, heard = started(Model())
    runtime.start(brief(resources=[{"name": "Draft", "kind": "note", "where": "Me and him goes to school.", "allowed": True}]))
    assert ended(heard) and heard[-1]["type"] == FINISHED
    assert heard[-1]["material"] == [{"name": "Draft", "kind": "note", "text": "Me and him goes to school."}]
    # A folder: each source names the file to open and the passage that was read.
    (tmp_path / "first.txt").write_text("The first study followed 120 office workers for six months.", encoding="utf-8")
    runtime, heard = started(Model(form={"answer": "120 workers. [1]", "used": [1]}))
    runtime.start(brief(capabilities=["documents"], resources=[{"name": "Studies", "kind": "folder", "where": str(tmp_path), "allowed": True}], title="How many workers?", description=""))
    assert ended(heard)
    source = heard[-1]["sources"][0]
    assert source["path"] == "Studies: first.txt" and Path(source["open"]) == tmp_path / "first.txt" and "120 office workers" in source["excerpt"]
    assert heard[-1]["material"] == []


def test_the_decision_stays_in_view_and_the_review_moves_nothing_by_itself():
    sheet = (WEB / "noir.css").read_text(encoding="utf-8")
    bar = re.search(r"\.review-bar \{([^}]*)\}", sheet).group(1)
    assert "position: sticky" in bar and "top: 0" in bar  # Approve and Send back never scroll away
    page = (WEB / "review.js").read_text(encoding="utf-8")
    top = page[page.index("  function bar("):page.index("  function page(")]
    assert "store.approve(" in top and "store.sendBack(" in top  # and they are in that bar
    # A source's Open hands this side the way to open it (the address or the file), not the whole row:
    # in the first run through the real window the row was handed over, and nothing opened.
    assert "() => open(source.open)" in page and "() => open(source)" not in page
    for name in ("review.js", "reading.js"):
        text = (WEB / name).read_text(encoding="utf-8")
        assert not re.search(r"\.status\s*=[^=]", text) and "heard(" not in text and "api().start" not in text, name
    order = (WEB / "index.html").read_text(encoding="utf-8")
    places = [order.index(f'src="{name}.js"') for name in ("store", "reading", "kit", "review", "pages")]
    assert places == sorted(places)


# ------------------------------------------------------------ a report from the web

def test_a_report_keeps_its_headings_and_the_small_places_show_only_the_answer(played):
    blocks = played["report"]["blocks"]
    assert [(kind, level) for kind, level, _ in blocks] == [("p", 0), ("ul", 0), ("h", 2), ("h", 3), ("p", 0), ("ul", 0), ("p", 0), ("h", 3), ("p", 0), ("p", 0), ("p", 0)]
    assert blocks[2][2] == "Sources, and what each says" and blocks[3][2] == "Desk Review" and blocks[6][2] == "https://example.org/desks?a=1&b=2"
    # A block, a panel or the introduction shows the answer, not the list of sources under it.
    assert played["report"]["lead"] == "Only 1 of the 2 pages could be opened, so this rests on that one page.\n\n- The desks help a little. (example.org)"
    assert played["report"]["plain"] == "No heading here.\nSecond line." and played["report"]["onlyHeading"] == "## Sources"  # never nothing
    for name, shown in (("blocks.js", "reading.lead(one.text)"), ("inspector.js", "reading.lead(result.text)"), ("guide.js", "reading.lead(at.result.text)")):
        assert shown in (WEB / name).read_text(encoding="utf-8"), name


def test_an_address_in_a_result_is_something_to_press_and_is_opened_by_the_app(played):
    whole = "https://example.org/desks?a=1&b=2"
    assert played["addresses"]["alone"] == [{"text": whole, "bold": False, "link": whole}]
    pieces = played["addresses"]["inWords"]
    # What closes a sentence is not the address; a bracket opened inside the address is.
    assert [piece.get("link") for piece in pieces if piece.get("link")] == ["https://example.org/a_(b)", "http://x.example/y"]
    assert "".join(piece["text"] for piece in pieces) == "See (https://example.org/a_(b)), and this: http://x.example/y."  # no word is lost
    assert [piece["text"] for piece in pieces if piece["bold"]] == ["this"]
    assert all("link" not in piece for piece in played["addresses"]["none"])
    review = (WEB / "review.js").read_text(encoding="utf-8")
    # Pressed, it goes to the app's side, which opens it in the user's own browser: the window itself never follows it.
    assert 'open({ kind: "link", target: piece.link })' in review and "href" not in review and "location" not in review


def test_a_source_says_whether_its_page_was_read_in_the_engines_words(played):
    read, unread = played["readSources"]
    assert read["read"] is True and read["note"] == "published 1 December 2026 · read from the page" and read["excerpt"] == "The desk helped a little."
    assert unread["read"] is False and unread["note"].endswith("not opened (the site refused): only the search result's own words")
    review = (WEB / "review.js").read_text(encoding="utf-8")
    # What is behind a source is named for what it is: never "the page" for a search result's words.
    assert 'source.read === true ? "The start of the page as it was read" : source.read === false ? "The search result’s own words" : ""' in review
    blocks = (WEB / "blocks.js").read_text(encoding="utf-8")
    assert 'detail.kind === "pages"' in blocks and "one.went" in blocks  # how each page went is the engine's line, not the page's guess
