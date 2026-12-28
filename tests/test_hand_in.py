"""Handing in, the app's side (25 December 2026): what goes, the PDF, how a thing stands where it is handed in, the page that is opened,
and what came of it. The user said "Build it" to five pictures, whose first rule is that only the student presses Submit.

The reading is the made-up one a real helper program wrote down (tests/test_course_reader.py), looked at by the real Connections. The browser,
the folder and the printing are stand-ins: no test opens a page or starts a browser (conftest.the_users_browser_kept_out). The helper that
fills the box is played in tests/test_browser_helper.py, and in real browsers by evals/school/hand-in/."""

import json
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from concierge import hand_in
from concierge.ai_rules import AIRules
from concierge.browser import SHIPPED, PracticeHelper
from concierge.browser.host import Host, site_dir
from concierge.connections import Connections, canvas_whole
from concierge.hand_in import FILE, OWN_FILE, TYPED, HandIns, as_html, as_page, as_text, pieces_of, stands, steps
from concierge.ui import workspace
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_ai_rules import course as course_says
from tests.test_connections import LINK
from tests.test_course_reader import NOW, home
from tests.test_papers import pdf as drawn

HERE = datetime(2026, 12, 19, 21, 2).astimezone()  # two past nine in the evening, on this computer's clock
PIECES = [{"head": "Question 1", "text": "It is 3 mA."}, {"head": "Question 2", "text": "It halves."}]


def pdf(*pages) -> bytes:
    """A PDF of pages of lines, each line under the one before."""
    return drawn(*([(72, 72 + 20 * at, words) for at, words in enumerate(page)] for page in pages))


def said(at: datetime) -> str:
    return at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def due(days=1, hour=23, minute=59) -> str:
    return said((HERE + timedelta(days=days)).replace(hour=hour, minute=minute))


# ---------------------------------------------------------------- what goes


def markup(text):
    return as_html(pieces_of([{"head": "", "text": text}]))


def test_an_answer_goes_as_paragraphs_lists_tables_and_code_with_everything_else_as_plain_words():
    assert markup("One.\nTwo & <b>three</b>.") == "<p>One.</p><p>Two &amp; &lt;b&gt;three&lt;/b&gt;.</p>"  # nothing a model wrote is ever markup of the page's
    assert markup("**Answer:** 3 `mA`") == "<p><strong>Answer:</strong> 3 <code>mA</code></p>"
    assert markup("1. first\n2) second\n- a\n* b\n3. third") == "<ol><li>first</li><li>second</li></ol><ul><li>a</li><li>b</li></ul><ol start=\"3\"><li>third</li></ol>"
    assert markup("| t | h |\n|---|:-:|\n| 1 | 4.9 |") == "<table><tr><td>t</td><td>h</td></tr><tr><td>1</td><td>4.9</td></tr></table>"
    assert markup("## Setup\n```py\nif a < b:\n    print('$x$')\n```\nDone.") == "<p><strong>Setup</strong></p><pre>if a &lt; b:\n    print('$x$')</pre><p>Done.</p>"
    assert markup('<script>alert(1)</script><img src=x onerror="y">') == '<p>&lt;script&gt;alert(1)&lt;/script&gt;&lt;img src=x onerror="y"&gt;</p>'


def test_formulas_go_the_way_a_course_sites_box_writes_them_and_money_stays_money():
    assert markup("So $I = V/R$ and $$\nx^2\n$$ and \\(a_1\\) and \\[b\\].") == "<p>So \\(I = V/R\\) and $$x^2$$ and \\(a_1\\) and $$b$$.</p>"
    assert markup("It costs $5 and $10, or $5-$10.") == "<p>It costs $5 and $10, or $5-$10.</p>"
    assert markup("where $a < b$ holds, and $n$ is even") == "<p>where \\(a &lt; b\\) holds, and \\(n\\) is even</p>"
    assert markup("Take $5, or 5$, or $5 each$.") == "<p>Take $5, or 5$, or $5 each$.</p>" and markup("It comes to $4,950$ in all.") == "<p>It comes to 4,950 in all.</p>"
    has = lambda text: hand_in.has_formulas(pieces_of([{"text": text}]))  # noqa: E731
    assert has("$x^2$") and not has("$5 and $10") and not has("`$x^2$`") and not has("plain") and not has("$990$")


# What the review of 26 December 2026 found in what was handed in.


def test_a_power_written_with_two_stars_is_never_taken_for_bold():
    code = "```py\nd = (x**2 + y**2)**0.5\n```"
    assert as_text(pieces_of([{"text": code}])) == code and markup(code) == "<pre>d = (x**2 + y**2)**0.5</pre>"
    assert markup("It is `x**2 + y**2`, and x**2 + y**2 by hand.") == "<p>It is <code>x**2 + y**2</code>, and x**2 + y**2 by hand.</p>"
    assert as_text(pieces_of([{"text": "x**2 + y**2 and `a**b**c`"}])) == "x**2 + y**2 and `a**b**c`"
    assert markup("**Use `x**2` here**, (**so**) and **답**은") == "<p><strong>Use <code>x**2</code> here</strong>, (<strong>so</strong>) and <strong>답</strong>은</p>"
    assert markup("2 ** 3 ** 4 and **Answer:**three") == "<p>2 ** 3 ** 4 and <strong>Answer:</strong>three</p>"


def test_a_price_for_each_unit_is_no_formula_and_a_dollar_written_to_open_nothing_is_a_dollar():
    table = "| Quantity | Price ($/unit) | Revenue ($/day) |\n|---|---|---|\n| 3 | $5 | $15 |"
    assert markup(table) == "<table><tr><td>Quantity</td><td>Price ($/unit)</td><td>Revenue ($/day)</td></tr><tr><td>3</td><td>$5</td><td>$15</td></tr></table>"
    for money in ("Price ($/unit) falls while cost ($/unit) rises.", "The price is $5/unit, and at 100 units that is 500$.", "It raised $5M$ in all."):
        assert markup(money) == f"<p>{money}</p>" and not hand_in.has_formulas(pieces_of([{"text": money}])), money
    assert markup("It costs \\$5 and \\$10.") == "<p>It costs $5 and $10.</p>" and as_text(pieces_of([{"text": "It costs \\$5, or `\\$5` in the shell."}])) == "It costs $5, or `\\$5` in the shell."


def test_bold_words_with_code_among_them_and_bold_ones_slanted_too_leave_no_stars():
    assert as_text(pieces_of([{"text": "**Use `print` here** then stop, ***both***."}])) == "Use `print` here then stop, both."
    assert markup("*Example*: 5 * 3 * 2, 2*x*3, a*b* c and *p = *q") == "<p><em>Example</em>: 5 * 3 * 2, 2*x*3, a*b* c and *p = *q</p>"
    assert as_text(pieces_of([{"text": "*Example*: $x^*$ and $y^*$, 5 * 3."}])) == "Example: $x^*$ and $y^*$, 5 * 3."
    assert "<em>" not in markup("$x^*$ and $y^*$")
    assert markup("***both*** and a***b***c") == "<p><strong>both</strong> and a***b***c</p>"


@pytest.mark.parametrize("one", ["2k", "4m", "3 mol * 22.4 L/mol = 67.2 L", "n-1", "f(x)", "2x", "P(A | B)", "a, b, c", "2 \\pi r", "sin x", "3 < x", "|x|"])
def test_a_short_formula_is_one_whatever_it_is_made_of(one):
    assert hand_in._hold(f"So ${one}$ holds.")[1] == [(one, False)]


def test_a_line_between_bars_is_a_table_only_where_more_of_one_follows():
    assert markup("|x - 3| < 2 and so |x|") == "<p>|x - 3| &lt; 2 and so |x|</p>"
    assert markup("|a| = |b|\nThat is all.") == "<p>|a| = |b|</p><p>That is all.</p>"
    assert markup("| 1 | 2 |\n| 3 | a \\| b |") == "<table><tr><td>1</td><td>2</td></tr><tr><td>3</td><td>a | b</td></tr></table>"


def test_what_goes_as_plain_words_is_the_same_with_no_marks():
    assert as_text(pieces_of([{"head": "Question 1", "text": "**Yes**, so."}, {"text": "And no."}])) == "Question 1\nYes, so.\n\nAnd no."
    assert as_html(pieces_of(PIECES)) == "<p><strong>Question 1</strong></p><p>It is 3 mA.</p><p><strong>Question 2</strong></p><p>It halves.</p>"


def test_only_words_are_ever_pieces():
    assert pieces_of(None) == [] and pieces_of([None, {"text": 7}, {"text": "  "}, "x", {"head": 5, "text": " a\r\n"}]) == [{"head": "", "text": "a"}]
    assert len(pieces_of([{"text": "x"}] * 100)) == 60


def test_the_page_that_is_printed_starts_each_question_on_a_page_of_its_own_and_draws_its_formulas():
    page = as_page(pieces_of([{"head": "Question 1", "text": "$x^2$ & so"}, {"text": "An aside."}]), "Set <2>", "CIVE 310")
    assert page.count("<section class=new>") == 1 and page.count("<section>") == 1 and "break-before: page" in page and "<h1>Set &lt;2&gt;</h1>" in page
    assert '<span class="m" data-block="0">x^2</span> &amp; so' in page and "katex.min.js" in page and "http://" not in page and "https://" not in page  # nothing is fetched for it


def test_which_page_each_question_is_on_is_read_from_the_pdf_and_never_guessed(tmp_path):
    (tmp_path / "a.pdf").write_bytes(pdf(["Problem set 2", "Question 1", "One."], ["and more of it, as Question 2 says"], ["Question 2", "Two."], ["Question 3"]))
    assert hand_in.pages_of(tmp_path / "a.pdf", ["Question 1", "Question 2", "Question 3"]) == [{"head": "Question 1", "from": 1, "to": 2}, {"head": "Question 2", "from": 3, "to": 3}, {"head": "Question 3", "from": 4, "to": 4}]
    assert hand_in.pages_of(tmp_path / "a.pdf", ["Question 1", "Question 7"]) == [] and hand_in.pages_of(tmp_path / "a.pdf", ["Question 1", "Question 3", "Question 2"]) == []


# ---------------------------------------------------------------- how it stands, in words


def line(**more):
    return {"key": "canvas", "name": "Canvas", "ways": ["typed"], "sure": True, "tells": True, "in": False, "at": "", "until": "", "tries": 0, "used": 0, **more}


def told(one, due_="", day=False):
    got = stands(one, due_, day, HERE)
    return got["says"], got["strong"], got["hold"]


def test_until_when_how_often_and_whether_it_is_in_already():
    sunday = f"{HERE + timedelta(days=2):%A} 23:59"
    assert told(line(until=due(2)), due(2)) == (f"Canvas takes it until {sunday}, as many times as you like. Nothing is handed in yet.", sunday, "")
    assert told(line(), due(0)) == ("It's due today 23:59. You can hand it in as many times as you like. Nothing is handed in yet.", "today 23:59", "")
    assert told(line(until=due(3), tries=3, used=1), due(1))[0] == f"It is due tomorrow 23:59. Canvas takes it until {HERE + timedelta(days=3):%A} 23:59. You have 2 tries left. Nothing is handed in yet."
    assert told(line(tries=2, used=1, **{"in": True, "at": said(HERE.replace(hour=20, minute=41))}), due(1))[0] == "It's due tomorrow 23:59. You have 1 try left. You handed it in today 20:41 already."
    assert told(line(group=True), "")[0] == "It has no due date. You can hand it in as many times as you like. Nothing is handed in yet. It is a group's: one of you hands it in for everyone."
    far = HERE + timedelta(days=30)
    assert told(line(), due(30))[1] == f"{far:%a} {far.day} {far:%b} 23:59" and told(line(), f"{HERE + timedelta(days=1):%Y-%m-%d}", True)[1] == "tomorrow"


def test_a_place_that_cant_say_doesnt_pretend_to():
    says, strong, hold = told(line(sure=False, tells=False), due(1))
    assert says == "It's due tomorrow 23:59." and hold == "" and strong == "tomorrow 23:59"  # neither "nothing is handed in" nor "as many times as you like"
    assert told(line(sure=False, tells=False), due(-1))[0] == "It was due yesterday 23:59. The place may mark it late."


def test_late_shut_and_used_up_are_said_and_the_last_two_hold_it():
    assert told(line(), due(-1))[0] == "It was due yesterday 23:59. Canvas may mark it late. Nothing is handed in yet."
    assert told(line(until=due(1)), due(-1))[0] == "It was due yesterday 23:59. Canvas takes it until tomorrow 23:59, marked late. Nothing is handed in yet."
    assert told(line(until=due(-1)), due(-1)) == ("Canvas stopped taking it yesterday 23:59.", "", "Canvas isn't taking this one any more.")
    assert told(line(closed="Opens in the new year."), due(5)) == ("Canvas isn't taking it: Opens in the new year.", "", "Canvas isn't taking this one now.")
    assert told(line(tries=1, used=1), due(1))[2] == "Canvas takes no more tries at this one." and "handed it in once" in told(line(tries=1, used=1), due(1))[0]


def words(step):
    return "".join(one.get("t") or one.get("b") or f"[{one['k']}]" for one in step)


def test_what_is_left_to_do_is_said_for_the_page_it_is_and_the_last_step_is_always_theirs():
    typed = [words(one) for one in steps(line(), TYPED, "Site note 2", [])]
    assert typed == ["Press Start Assignment or Text Entry if the page shows it.", "Click in the box and press [Ctrl][V].", "Read it, then press Submit."]
    assert words(steps(line(), FILE, "x", [])[0]).endswith("File Upload if the page shows it.") and words(steps(line(sure=False), FILE, "x", [])[0]) == "Find where the page takes your work: often Start Assignment."
    assert "from the folder Noir opened" in words(steps(line(), OWN_FILE, "x", [])[1]) and words(steps(line(reply=True), TYPED, "x", [])[-1]) == "Read it, then press Post Reply."
    on = [{"head": "Question 1", "from": 1, "to": 2}, {"head": "Question 2", "from": 3, "to": 3}]
    marked = [words(one) for one in steps(line(name="Gradescope", by_page=True), FILE, "Problem set 2", on)]
    assert marked[0] == "Press Problem set 2 in the list there, and choose to hand in a PDF." and marked[2] == "Say which page each question is on: Question 1 on pages 1 to 2, Question 2 on page 3."
    assert marked[-1] == "Press Submit. It's handed in only then." and words(steps(line(by_page=True), OWN_FILE, "x", [])[2]) == "Say which page each question is on, if it asks."


# ---------------------------------------------------------------- where a thing can be handed in, of what was read


class Clock:
    def __init__(self, at=NOW):
        self.at = at

    def __call__(self):
        return self.at


class School:
    """The made-up courses read through the helper, as its real program wrote them down, with Connections looking at them. `change(title, **fields)`
    puts one assignment another way and hands the course over again."""

    def __init__(self, tmp_path, me="77"):
        self.clock, self.me = Clock(), me
        self.places, self.helper, _ = home(tmp_path)
        self.places._now = self.clock
        self.helper._now = self.clock
        self.reading, _ = canvas_whole.practice(NOW)
        self.site = self.reading["site"]
        self.program = Host(self.helper.folder, lambda message: None, clock=lambda: said(self.clock.at))
        assert self.places.connect("canvas", "browser", {"agreed": True})["ok"]
        self.sent()

    def work(self, name):
        return next((course, one) for course in self.reading["courses"] for group in course["groups"] for one in group["assignments"] if one["name"] == name)

    def sent(self):
        self.program.hear({"type": "hello", "version": self.helper.status()["version"] or SHIPPED, "sites": [{"site": self.site, "kind": "canvas", "state": "read", "at": said(self.clock.at), "why": ""}]})
        for course in self.reading["courses"]:
            self.program.hear({"type": "course", "site": self.site, "course": json.loads(json.dumps(course))})
        self.program.hear({"type": "read", "site": self.site, "kind": "canvas", "listed": [course["id"] for course in self.reading["courses"]], "me": self.me})
        self.places.check("canvas")

    def change(self, title, **fields):
        self.work(title)[1].update(fields)
        self.sent()

    def ids(self, name):
        return [f"canvas:assignment:{self.work(name)[1]['id']}"]

    def at(self, name):
        got = self.places.handing(self.ids(name))
        return got["places"][0] if got.get("ok") else got


@pytest.fixture()
def school(tmp_path):
    return School(tmp_path)


def test_a_thing_read_whole_says_what_its_page_takes_until_when_and_who_is_there(school):
    essay = school.at("Essay draft")
    assert essay["ways"] == ["typed", "file"] and essay["sure"] is True and essay["tells"] is True and essay["in"] is False and essay["reply"] is False and essay["pdf"] is True
    assert (essay["site"], essay["course"], essay["assignment"], essay["me"]) == (school.site, "3", "5", "77") and essay["open"] == f"{school.site}/courses/3/assignments/5#submit" and essay["link"] == essay["open"][:-7]
    assert essay["seen"] == said(NOW) and essay["until"] == "" and essay["tries"] == 0
    school.change("Essay draft", submission_types=["online_upload"], extensions=["docx", ".PDF"], lock_at="2026-12-30T07:59:00Z", group=True, allowed_attempts=2, submission={"workflow_state": "unsubmitted", "attempt": 1, "extra": 1})
    essay = school.at("Essay draft")
    assert essay["ways"] == ["file"] and essay["takes"] == ".docx, .pdf" and essay["pdf"] is True and essay["until"] == "2026-12-30T07:59:00Z" and essay["group"] is True and (essay["tries"], essay["used"]) == (3, 1)
    school.change("Essay draft", extensions=["docx"])
    assert school.at("Essay draft")["pdf"] is False  # a place that takes Word files only is offered no PDF


def test_what_a_place_doesnt_take_on_its_own_page_is_said_and_offers_no_way(school):
    for types, tool, why in ((["external_tool"], "https://www.gradescope.com/launch", "It is handed in at another site, www.gradescope.com."), (["online_url"], "", "Canvas takes a web address for this one."),
                             (["on_paper", "media_recording"], "", "Canvas takes on paper or a recording for this one.")):
        school.change("Essay draft", submission_types=types, tool=tool)
        got = school.at("Essay draft")
        assert got.get("ways", []) == [] and (got.get("why") == why or not got.get("ok", True)), (types, got)
    school.change("Essay draft", submission_types=["discussion_topic"])
    assert school.at("Essay draft")["ways"] == ["typed"] and school.at("Essay draft")["reply"] is True and "#submit" not in school.at("Essay draft")["open"]


def test_where_two_places_list_it_the_one_that_takes_it_comes_first(school):
    """A course site often only points to the other place, which is where it is handed in."""
    essay = school.ids("Essay draft")[0]
    item = next(one for one in school.places.listing()["due"]["items"] if one["id"] == essay)
    school.places._state["gradescope"] = {"way": "check", "values": {}, "items": [{**item, "id": "gradescope:engl110:essaydraft", "source": "gradescope", "link": "https://www.gradescope.com/courses/9", "merged": []}], "checked": said(NOW), "goes": {}, "courses": []}
    names = lambda: [(one["name"], one["ways"]) for one in school.places.handing([essay])["places"]]  # noqa: E731
    assert names() == [("Canvas", ["typed", "file"]), ("Gradescope", ["file"])]
    school.change("Essay draft", submission_types=["external_tool"], tool="https://www.gradescope.com/launch")
    assert names() == [("Gradescope", ["file"]), ("Canvas", [])]


def test_a_quiz_an_exam_and_a_course_that_is_over_are_never_handed_in_from_here(school):
    for ident in (school.ids("Quiz 6"), school.ids("Midterm bubble"), ["canvas:assignment:999"], [], None, 7, ["x"] * 20):
        assert school.places.handing(ident)["ok"] is False
    assert canvas_whole.hand_in(school.reading, school.ids("Quiz 6")[0])["ways"] == []  # and were it asked for by name, its page takes nothing from Noir
    school.change("Quiz 6", submission_types=["online_text_entry"], name="Worksheet 6")  # a quiz however it is named
    assert canvas_whole.hand_in(school.reading, school.ids("Worksheet 6")[0])["ways"] == []


def test_one_that_is_shut_says_why_in_the_sites_words(school):
    school.change("Essay draft", locked_for_user=True, lock_explanation="<p>This opens on <b>4 January</b>.</p>")
    assert school.at("Essay draft")["closed"] == "This opens on 4 January."
    school.change("Essay draft", lock_explanation="", lock_at="2020-01-01T00:00:00Z")
    assert school.at("Essay draft")["closed"] == ""  # shut because its time is over: that is said by the time


def test_a_calendar_link_knows_only_the_date_and_says_no_more(tmp_path):
    places, _, _ = home(tmp_path)
    assert places.connect("canvas", "feed", {"link": LINK})["ok"]
    item = next(one for one in places.listing()["due"]["items"] if one["sort"] == "hand_in")
    (one,) = places.handing([item["id"]])["places"]
    assert one["ways"] == ["typed", "file"] and one["sure"] is False and one["tells"] is False and one["link"] and "site" not in one


# ---------------------------------------------------------------- the page that is opened


class Printer:
    def __init__(self, there=True, works=True):
        self.there, self.works, self.pages = there, works, []

    def find(self):
        return "C:/browser.exe" if self.there else ""

    def make(self, page, to):
        self.pages.append(page)
        if self.works:
            to.parent.mkdir(parents=True, exist_ok=True)
            to.write_bytes(pdf(["Essay draft", "Question 1", "One."], ["Question 2", "Two."]))
        return self.works


class Desk:
    """What a hand-in does on the computer, written down: the addresses opened, the files shown, the notices."""

    def __init__(self, school, tmp_path, **more):
        self.opened, self.shown, self.notices, self.printer, self.naps, self.opens = [], [], [], Printer(), [], True
        self.path = tmp_path / hand_in.FILE_NAME
        self.of = lambda **again: HandIns(self.path, school.places, printer=self.printer, opener=lambda address: (self.opened.append(address), self.opens)[1], show=self.shown.append, say=self.notices.append, now=school.clock,
                                          nap=self.naps.append, **{"after": (), **more, **again})
        self.hands = self.of()


def told_for(school, name="Essay draft", **more):
    return {"ids": school.ids(name), "pieces": PIECES, "title": name, "course": school.work(name)[0]["code"], "number": 2, "version": "v2", "key": "canvas", "way": TYPED, "path": "", "on": [], **more}


@pytest.fixture()
def desk(school, tmp_path):
    return Desk(school, tmp_path)


def test_the_sheet_is_told_how_it_stands_and_what_would_go(school, desk):
    got = desk.hands.look(told_for(school))
    (one,) = got["places"]
    assert got["ok"] and one["name"] == "Canvas" and one["says"].startswith("It's due ") and one["hold"] == "" and one["fresh"] is True and one["fills"] is False and one["can_fill"] is True
    assert got["html"] == as_html(PIECES) and got["text"] == as_text(PIECES) and got["formulas"] is False and got["nothing"] == "" and got["long"] == ""
    assert desk.hands.look(told_for(school, pieces=[]))["nothing"] == hand_in.NOTHING_TO_GO and desk.hands.look(told_for(school, pieces=[{"text": "x" * 100_001}]))["long"] == hand_in.TOO_LONG
    assert desk.hands.look(told_for(school, "Quiz 6"))["ok"] is False
    assert "me" not in one and "site" not in one  # who they are at the site is not the page's to know


def test_a_reading_that_is_not_from_just_now_is_asked_for_again_beside_the_sheet(school, desk):
    asked = []
    school.places.look_at = asked.append
    desk.hands.look(told_for(school, ask=True))
    assert asked == []  # read this minute
    school.clock.at = NOW + timedelta(minutes=5)
    assert desk.hands.look(told_for(school))["places"][0]["fresh"] is False and asked == []  # only when the sheet opens
    desk.hands.look(told_for(school, ask=True))
    assert asked == [school.ids("Essay draft")]


def test_the_press_opens_the_page_in_their_own_browser_and_writes_down_that_it_did(school, desk):
    got = desk.hands.open(told_for(school))
    assert got["ok"] and got["how"] == "opened" and desk.opened == [f"{school.site}/courses/3/assignments/5#submit"] and desk.shown == [] and got["tells"] is True and got["place"] == "Canvas" and len(got["steps"]) == 3
    kept = json.loads(desk.path.read_text(encoding="utf-8"))
    assert [(one["title"], one["version"], one["number"], one["way"], one["in"], one["at"]) for one in kept["opened"]] == [("Essay draft", "v2", 2, "typed", "", said(NOW))]
    assert "3 mA" not in desk.path.read_text(encoding="utf-8")  # that it was opened is kept, and nothing of what it says
    desk.hands.open(told_for(school, version="v3", number=3))
    assert [one["version"] for one in desk.hands.listing()["opened"]] == ["v3"]  # opened again: the one line says the newest


def test_nothing_is_opened_where_the_place_takes_no_more_or_there_is_nothing_to_hand_in(school, desk):
    assert desk.hands.open(told_for(school, pieces=[]))["why"] == hand_in.NOTHING_TO_GO and desk.hands.open(told_for(school, key="gradescope"))["ok"] is False
    assert desk.hands.open(told_for(school, way=OWN_FILE, path="C:/not/there.pdf"))["why"] == hand_in.FILE_GONE
    desk.opens = False
    assert desk.hands.open(told_for(school))["why"] == hand_in.NOT_OPENED
    desk.opens = True
    desk.opened.clear()
    school.change("Essay draft", lock_at="2026-12-19T00:00:00Z")
    assert desk.hands.open(told_for(school))["why"] == "Canvas isn't taking this one any more."
    assert desk.opened == [] and desk.hands.listing()["opened"] == [] and not desk.path.exists()


def test_a_file_is_shown_in_its_folder_beside_the_page(school, desk, tmp_path):
    mine = tmp_path / "scan.pdf"
    mine.write_bytes(b"%PDF")
    got = desk.hands.open(told_for(school, way=OWN_FILE, path=str(mine), pieces=[]))
    assert got["ok"] and desk.shown == [mine] and len(desk.opened) == 1 and mine.read_bytes() == b"%PDF"

    def broken(path):
        raise OSError("no file window")

    desk.hands._show = broken
    assert desk.hands.open(told_for(school, way=OWN_FILE, path=str(mine)))["ok"] is True  # its place is copied all the same


def test_a_file_of_their_own_is_no_version_of_noirs_draft(school, desk, tmp_path):
    mine = tmp_path / "scan.pdf"
    mine.write_bytes(b"%PDF")
    desk.hands.open(told_for(school, way=OWN_FILE, path=str(mine), number=2, version="v2"))
    (one,) = desk.hands.listing()["opened"]
    assert one["way"] == OWN_FILE and one["number"] == 0 and one["version"] == ""
    desk.hands.open(told_for(school, number=2, version="v2"))
    assert desk.hands.listing()["opened"][0]["number"] == 2


def test_the_pdf_is_made_in_noirs_own_folder_and_shown_page_by_page(school, desk, tmp_path):
    got = desk.hands.pdf(told_for(school))
    folder = Path(got["path"]).parent.parent
    assert got["ok"] and folder.parent == tmp_path / "hand in" / "ENGL 110" and re.fullmatch(r"Essay draft \w+", folder.name) and Path(got["path"]).parent.name == "version 2" and got["name"] == "Essay draft.pdf" and Path(got["path"]).is_file()
    assert len(got["pages"]) == 2 and got["pages"][0]["src"].startswith("data:image/png;base64,") and got["more"] == 0
    assert got["on"] == [{"head": "Question 1", "from": 1, "to": 1}, {"head": "Question 2", "from": 2, "to": 2}] and "3 mA" in desk.printer.pages[0]
    opened = desk.hands.open(told_for(school, way=FILE, path=got["path"], on=got["on"]))
    assert opened["ok"] and desk.shown == [Path(got["path"])]
    assert desk.hands.pdf(told_for(school, title='../..\\x:"y"'))["path"].startswith(str(tmp_path / "hand in"))  # a title is never a way out of the folder
    assert desk.hands.pdf(told_for(school, pieces=[{"text": "A post."}]))["on"] == []  # what has no questions has no pages to say


def test_two_things_of_one_name_never_share_a_file(school, desk):
    of = lambda *ids: Path(desk.hands.pdf(told_for(school, title="Peer review", ids=list(ids)))["path"])  # noqa: E731
    first, second, pasted = of("canvas:assignment:12"), of("canvas:assignment:13"), of("gradescope:ENGL 110:Peer review")
    assert len({first, second, pasted}) == 3 and all(one.name == "Peer review.pdf" and one.is_file() for one in (first, second, pasted)) and of("canvas:assignment:12") == first


def test_a_pdf_that_cant_be_made_says_so_and_what_else_can_be_done(school, desk):
    assert desk.hands.pdf(told_for(school, pieces=[]))["why"] == hand_in.NOTHING_TO_GO
    desk.printer.works = False
    assert desk.hands.pdf(told_for(school)) == {"ok": False, "why": hand_in.NOT_MADE}
    desk.printer.there = False
    assert desk.hands.pdf(told_for(school)) == {"ok": False, "why": hand_in.NO_BROWSER}


def test_one_made_before_and_held_open_is_left_and_the_next_goes_beside_it(school, desk, monkeypatch):
    first = Path(desk.hands.pdf(told_for(school))["path"])
    real = Path.unlink

    def held(self, *more, **also):
        if self == first:
            raise PermissionError("open in a reader")
        return real(self, *more, **also)

    monkeypatch.setattr(Path, "unlink", held)
    assert Path(desk.hands.pdf(told_for(school))["path"]).name == "Essay draft (2).pdf" and first.is_file()


def test_the_real_printer_is_started_with_no_window_no_way_to_any_site_and_a_profile_it_throws_away(tmp_path, monkeypatch):
    monkeypatch.undo()  # the real make, with the program itself played
    ran = []

    def run(command, **more):
        ran.append((command, more))
        Path(next(one for one in command if one.startswith("--print-to-pdf=")).split("=", 1)[1]).write_bytes(b"%PDF-made")

    monkeypatch.setattr(hand_in.subprocess, "run", run)
    monkeypatch.setattr(hand_in.Printer, "find", lambda self: "C:/browser.exe")
    assert hand_in.Printer().make("<p>x</p>", tmp_path / "a" / "b.pdf") is True and (tmp_path / "a" / "b.pdf").read_bytes() == b"%PDF-made"
    (command, more), = ran
    assert command[0] == "C:/browser.exe" and "--headless=new" in command and "--host-resolver-rules=MAP * ~NOTFOUND" in command and more["timeout"] == hand_in.PRINT_SECONDS
    profile = next(one for one in command if one.startswith("--user-data-dir=")).split("=", 1)[1]
    assert "noir-print-" in profile and not Path(profile).parent.exists()  # its folder is gone with it
    monkeypatch.setattr(hand_in.subprocess, "run", lambda command, **also: Path(next(one for one in command if one.startswith("--print-to-pdf=")).split("=", 1)[1]).write_bytes(b"<html>Not today</html>"))
    assert hand_in.Printer().make("x", tmp_path / "d.pdf") is False and not (tmp_path / "d.pdf").exists()  # whatever came back, only a PDF is one
    monkeypatch.setattr(hand_in.subprocess, "run", lambda *told, **also: None)
    assert hand_in.Printer().make("x", tmp_path / "c.pdf") is False and not (tmp_path / "c.pdf").exists()


# ---------------------------------------------------------------- afterwards


def test_once_the_place_has_it_that_is_said_once_with_the_version_and_the_time(school, desk):
    desk.hands.open(told_for(school))
    desk.hands.heard()
    assert desk.notices == [] and desk.hands.listing()["opened"][0]["state"] == "waiting"
    school.clock.at = NOW + timedelta(minutes=20)
    school.change("Essay draft", submission={"workflow_state": "submitted", "submitted_at": said(NOW + timedelta(minutes=12)), "attempt": 1})
    desk.hands.heard()
    desk.hands.heard()
    (one,) = desk.hands.listing()["opened"]
    clock = (NOW + timedelta(minutes=12)).astimezone().strftime("%H:%M")
    assert one["state"] == "in" and one["says"] == f"Handed in today {clock}" and one["number"] == 2 and one["in"] == said(NOW + timedelta(minutes=12))
    assert desk.notices == [{"title": "Canvas has Essay draft", "text": f"Handed in today {clock}.", "open": school.ids("Essay draft")[0]}]  # once, and by the clock only while nobody looks (background.said)
    assert desk.of().listing()["opened"][0]["state"] == "in"  # and Noir opened again still knows


def test_where_the_place_says_no_time_it_is_said_when_noir_saw_it_there(school, desk):
    seen = {"in": False}
    line = {"key": "g", "name": "Gradescope", "link": "https://x.test", "ways": ["file"], "sure": False, "tells": True, "in": False, "at": "", "seen": ""}
    school.places.handing = lambda ids: {"ok": True, "title": "Problem set 2", "course": "CIVE 310", "due": "", "day": False, "places": [{**line, **seen}]}
    desk.hands.open({"ids": ["g:1"], "pieces": PIECES, "key": "g", "way": TYPED})
    seen["in"] = True
    desk.hands.heard()
    clock = NOW.astimezone().strftime("%H:%M")
    assert desk.notices[0]["text"] == f"Seen there today {clock}." and desk.of().listing()["opened"][0]["says"] == f"Seen there today {clock}"  # never as when they handed it in
    desk.hands.open({"ids": ["g:1"], "pieces": PIECES, "key": "g", "way": TYPED})
    desk.hands.heard()
    assert desk.hands.listing()["opened"][0]["in"] == "" and len(desk.notices) == 1  # it was there already as the page was opened again, and nothing says whether this is a new one


def test_one_handed_in_before_the_page_was_opened_is_not_this_one(school, desk):
    school.change("Essay draft", submission={"workflow_state": "submitted", "submitted_at": said(NOW - timedelta(days=1)), "attempt": 1})
    desk.hands.open(told_for(school))
    desk.hands.heard()
    assert desk.hands.listing()["opened"][0]["in"] == "" and desk.notices == []
    school.change("Essay draft", submission={"workflow_state": "submitted", "submitted_at": said(NOW + timedelta(minutes=3)), "attempt": 2})
    desk.hands.heard()
    assert desk.hands.listing()["opened"][0]["state"] == "in"


def test_handed_in_again_the_place_is_never_said_to_have_nothing(school, desk):
    before = NOW - timedelta(days=1)
    school.change("Essay draft", submission={"workflow_state": "submitted", "submitted_at": said(before), "attempt": 1})
    desk.hands.open(told_for(school))
    school.clock.at = NOW + timedelta(minutes=30)
    school.sent()
    (one,) = desk.hands.listing()["opened"]
    clock = NOW.astimezone().strftime("%H:%M")
    assert one["state"] == "waiting" and one["before"] is True
    assert one["says"] == f"You opened its page today {clock}. Canvas has the one you handed in before, and Noir has seen nothing newer there."


def test_a_new_one_is_told_from_the_one_before_by_its_own_time_whatever_this_computers_clock_says(school, desk):
    # The computer's clock three minutes ahead of the site's: the new one came "before" the page was opened.
    before = NOW - timedelta(minutes=4)
    school.change("Essay draft", submission={"workflow_state": "submitted", "submitted_at": said(before), "attempt": 1})
    desk.hands.open(told_for(school))
    desk.hands.heard()
    assert desk.hands.listing()["opened"][0]["in"] == ""
    school.change("Essay draft", submission={"workflow_state": "submitted", "submitted_at": said(NOW - timedelta(minutes=2)), "attempt": 2})
    desk.hands.heard()
    assert desk.hands.listing()["opened"][0]["state"] == "in"


def test_where_a_place_says_no_time_a_second_one_cannot_be_told_and_that_is_said(tmp_path):
    class Checked:
        def handing(self, ids):
            return {"ok": True, "title": "Lab 3", "course": "BIO 201", "due": due(2), "day": False, "places": [line(key="gradescope", name="Gradescope", ways=["file"], link="https://www.gradescope.com/courses/1", seen=said(HERE), **{"in": True})]}

        def look_at(self, ids):
            pass

        def filler(self):
            return None

    (tmp_path / "mine.pdf").write_bytes(b"%PDF")
    hands = HandIns(None, Checked(), opener=lambda address: True, show=lambda path: None, now=lambda: HERE, nap=lambda seconds: None, after=())
    assert hands.open({"ids": ["gradescope:1"], "key": "gradescope", "way": OWN_FILE, "path": str(tmp_path / "mine.pdf")})["ok"]
    hands.heard()
    (one,) = hands.listing()["opened"]
    assert one["state"] == "waiting" and one["before"] is True and one["says"].endswith("Gradescope has the one you handed in before, and doesn't say when it got it, so Noir can't tell whether this one arrived.")


def test_a_page_opened_and_nothing_handed_in_is_said_only_once_the_place_was_read_since(school, desk):
    desk.hands.open(told_for(school))
    school.clock.at = NOW + timedelta(minutes=30)
    assert desk.hands.listing()["opened"][0]["state"] == "waiting"  # half an hour on, and nobody has looked since
    school.sent()
    (one,) = desk.hands.listing()["opened"]
    clock = NOW.astimezone().strftime("%H:%M")
    assert one["state"] == "not_in" and one["says"].startswith(f"You opened its page today {clock}, and Canvas still has nothing from you. It is due ")
    school.clock.at = NOW + timedelta(minutes=5)
    desk.hands.open(told_for(school))
    school.clock.at = NOW + timedelta(minutes=8)
    school.sent()
    assert desk.hands.listing()["opened"][0]["state"] == "waiting"  # opened three minutes ago, and read since: they are writing
    school.clock.at = NOW + timedelta(minutes=16)
    assert desk.hands.listing()["opened"][0]["state"] == "not_in"
    school.clock.at = NOW + timedelta(days=7)
    school.sent()
    assert desk.hands.listing()["opened"][0]["state"] == "waiting"  # long past its date: the list of what is due says so, and this no longer does


def test_dropped_it_is_brought_up_no_more(school, desk):
    desk.hands.open(told_for(school))
    assert desk.hands.drop(school.ids("Essay draft"))["opened"] == [] and desk.of().listing()["opened"] == []
    school.change("Essay draft", submission={"workflow_state": "submitted", "submitted_at": said(NOW + timedelta(minutes=3))})
    desk.hands.heard()
    assert desk.notices == []
    desk.hands.open(told_for(school))
    assert len(desk.hands.listing()["opened"]) == 1  # opened again, it counts again


def test_a_place_that_cant_tell_is_never_said_to_have_nothing(tmp_path):
    places, _, _ = home(tmp_path)
    clock = Clock()
    places._now = clock
    places.connect("canvas", "feed", {"link": LINK})
    item = next(one for one in places.listing()["due"]["items"] if one["sort"] == "hand_in" and one["due"] > said(NOW))
    opened = []
    hands = HandIns(tmp_path / "h.json", places, opener=lambda address: opened.append(address) or True, now=clock, nap=lambda n: pytest.fail("nothing is looked at again"), after=(1,))
    got = hands.open({"ids": [item["id"]], "pieces": PIECES, "key": "canvas", "way": TYPED})
    assert got["ok"] and got["tells"] is False and len(opened) == 1
    clock.at = NOW + timedelta(hours=5)
    places.check("canvas")
    assert hands.listing()["opened"][0]["state"] == "waiting"


def until(done, seconds=5):
    end = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < end, "it never came"
        time.sleep(0.01)


def test_the_place_is_looked_at_a_few_times_in_the_minutes_after_and_not_once_it_is_in(school, tmp_path):
    desk, asked = Desk(school, tmp_path, after=(90, 300, 900)), []
    school.places.look_at = asked.append
    desk.hands.open(told_for(school))
    until(lambda: not any(one.name == "noir-hand-in" for one in threading.enumerate()))
    assert desk.naps == [90, 210, 600] and asked == [school.ids("Essay draft")] * 3
    asked.clear()

    def arrives(seconds):
        desk.hands._opened[-1]["in"] = said(NOW)

    desk.hands._nap = arrives
    desk.hands.open(told_for(school))
    until(lambda: not any(one.name == "noir-hand-in" for one in threading.enumerate()))
    assert asked == []


def test_back_at_noirs_window_the_place_is_looked_at_now_and_not_again_at_every_glance(school, desk):
    asked = []
    school.places.look_at = asked.append
    desk.hands.back()
    assert asked == []
    desk.hands.open(told_for(school))
    assert desk.hands.back()["opened"][0]["state"] == "waiting" and asked == [school.ids("Essay draft")]
    desk.hands.back()
    assert len(asked) == 1
    desk.hands._looked = time.monotonic() - 60
    desk.hands.back()
    assert len(asked) == 2
    desk.hands._looked, school.clock.at = 0.0, NOW + timedelta(hours=3)
    desk.hands.back()
    assert len(asked) == 2  # hours on, the usual reading is enough


def test_a_record_changed_by_hand_or_unreadable_stops_nothing(school, desk):
    for text in ("{", "[]", '{"opened": 7, "fill": 3}', json.dumps({"opened": [None, {"ids": []}, {"title": "x"}, {"ids": ["a"], "title": "x", "course": "", "key": "canvas", "place": "Canvas", "at": "soon", "version": "", "in": ""},
                                                                             {"ids": ["a"], "title": "x", "course": "", "key": "canvas", "place": "Canvas", "at": "2026-12-19T22:00:00", "version": "", "in": ""}], "fill": {"on": True, "agreed": ""}})):
        desk.path.write_text(text, encoding="utf-8")
        mine = desk.of()
        assert mine.listing()["opened"] == [] and mine.listing()["fill"]["on"] is False  # on with no yes written down is not on
        mine.heard()


# ---------------------------------------------------------------- one course looked at again


def test_looking_again_asks_the_reader_for_one_course_and_what_it_hands_over_is_that_course_alone(school):
    school.clock.at = NOW + timedelta(minutes=10)
    school.places.look_at(school.ids("Essay draft"))
    (order,) = school.program.orders()["looks"]
    assert (order["site"], order["course"]) == (school.site, "3") and re.fullmatch(r"[0-9a-f]{32}", order["id"])
    school.places.look_at(school.ids("Essay draft"))
    assert len(school.program.orders()["looks"]) == 1 and school.program.orders()["looks"][0]["id"] != order["id"]  # asked again it is a new order, and one course has one
    course, essay = school.work("Essay draft")
    essay["submission"] = {"workflow_state": "submitted", "submitted_at": said(school.clock.at), "attempt": 1}
    where = school.helper.folder / "sites" / site_dir(school.site) / "read.json"
    before = json.loads(where.read_text(encoding="utf-8"))
    mark = school.places.listing()
    school.program.hear({"type": "look", "site": school.site, "course": "3", "me": "77", "groups": course["groups"]})
    after = json.loads(where.read_text(encoding="utf-8"))
    assert after["read"] == before["read"] and [one["id"] for one in after["courses"] if one != next(each for each in before["courses"] if each["id"] == one["id"])] == ["3"]  # it is no reading of everything
    assert mark and school.helper.changed() is not None
    school.places.check("canvas")
    got = school.at("Essay draft")
    assert got["in"] is True and got["at"] == said(school.clock.at) and got["seen"] == said(school.clock.at) and school.at("Problem set 9")["seen"] == said(NOW)
    school.clock.at += timedelta(minutes=5)
    assert "looks" not in school.program.orders()  # an order minutes old is not carried out


def test_a_look_that_is_not_as_it_should_be_changes_nothing(school):
    where = school.helper.folder / "sites" / site_dir(school.site) / "read.json"
    before = where.read_text(encoding="utf-8")
    for odd in ({"course": "9"}, {"course": "../3"}, {"groups": "words"}, {"site": "https://other.test"}, {"site": "file:///x"}):
        school.program.hear({"type": "look", "site": school.site, "course": "3", "me": "77", "groups": [], **odd})
    assert where.read_text(encoding="utf-8") == before


def test_a_place_that_is_checked_is_checked_again_and_the_window_is_told(tmp_path):
    mine = Connections(practice=True)
    listing = mine.connect("gradescope", "check", {"address": "https://www.gradescope.com", "agreed": True})
    if not listing.get("ok"):
        listing = mine.sign_in("gradescope")
    until(lambda: any(one["source"] == "gradescope" for one in mine.listing()["due"]["items"]))
    item = next(one for one in mine.listing()["due"]["items"] if one["source"] == "gradescope" and one["sort"] == "hand_in")
    got = mine.handing([item["id"]])["places"][0]
    assert got["name"] == "Gradescope" and got["ways"] == ["file"] and got["by_page"] is True and got["tells"] is True and got["sure"] is False
    asked, said_ = [], []
    mine.check = lambda key, asked_=False: asked.append(key)
    mine._say = lambda: said_.append(True)
    mine.look_at([item["id"]])
    until(lambda: said_)
    assert asked == ["gradescope"]


# ---------------------------------------------------------------- the helper that puts it in


def there(school, version=SHIPPED, sites=True, state="read", paused=False):
    school.program.hear({"type": "status", "version": version, "paused": paused, "sites": [{"site": school.site, "kind": "canvas", "state": state, "at": said(school.clock.at), "why": ""}] if sites else []})


def test_filling_is_off_until_they_agree_and_says_what_it_is_first(school, desk):
    there(school)
    fill = desk.hands.listing()["fill"]
    assert fill["here"] is True and fill["on"] is False and fill["agreed"] is False and fill["there"] is True and "It can't press Submit. That is always you." in fill["told"] and "rules don't allow" in fill["warning"]
    assert any("Canvas may save what is in the box as a draft" in one for one in fill["told"])  # that this is more than reading
    assert desk.hands.look(told_for(school))["places"][0]["fills"] is False
    refused = desk.hands.switch(True, False)
    assert refused["ok"] is False and refused["why"] == "Tick the box first." and refused["fill"]["on"] is False
    got = desk.hands.switch(True, True)
    assert got["ok"] and got["fill"]["on"] and desk.hands.look(told_for(school))["places"][0]["fills"] is True
    assert desk.of().listing()["fill"]["on"] is True
    off = desk.hands.switch(False)
    assert off["fill"]["on"] is False and off["fill"]["agreed"] is True and desk.hands.switch(True)["ok"]  # their yes is asked for once


def fill_on(school, desk, helped="opened"):
    there(school)
    desk.hands.switch(True, True)
    orders = []

    def takes(seconds):  # the helper hears its orders while Noir waits for it
        order = school.program.orders().get("fill")
        if order:
            orders.append(order)
            if helped:
                school.program.hear({"type": "filled", "id": order["id"], "how": helped})

    desk.hands._nap = takes
    return orders


def test_with_the_helper_the_page_is_the_helpers_to_open_and_it_is_told_one_order_once(school, desk):
    orders = fill_on(school, desk)
    got = desk.hands.open(told_for(school))
    assert got["how"] == "helper" and desk.opened == []  # the page is opened once, by the helper
    assert orders == [{"id": got["order"], "site": school.site, "course": "3", "assignment": "5", "user": "77", "html": as_html(PIECES), "title": "Essay draft", "says": "Version 2"}]
    assert "fill" not in school.program.orders()  # taken: it is no longer an order
    assert desk.hands.filled(got["order"]) == {"how": "opened", "says": hand_in.FILLED["opened"]}
    school.program.hear({"type": "filled", "id": got["order"], "how": "filled"})
    assert desk.hands.filled(got["order"])["says"] == "Your answer is in the box, in your browser. Read it there, then press Submit." and desk.hands.filled("x") == {"how": "", "says": ""}
    assert set(hand_in.FILLED) == set(__import__("concierge.browser.host", fromlist=["HOWS"]).HOWS)  # every word of the helper's has a sentence


def test_an_answer_is_not_left_lying_in_the_helpers_orders(school, desk):
    fill_on(school, desk)
    lies = lambda: json.loads((school.helper.folder / "orders.json").read_text(encoding="utf-8")).get("fill")  # noqa: E731
    order = {"id": "b" * 32, "site": school.site, "course": "3", "assignment": "5", "user": "77", "title": "Essay draft", "says": "Version 2", "html": "<p>x</p>"}
    school.helper.fill(order)
    desk.hands.filled("b" * 32)
    assert lies()  # still under way
    school.program.hear({"type": "filled", "id": "b" * 32, "how": "filled"})
    school.helper.fill(order)
    assert desk.hands.filled("b" * 32)["how"] == "filled" and not lies()  # over
    school.helper.fill(order)
    desk.of().start()
    assert not lies()  # and one of the last time Noir was open goes as it opens


def test_a_helper_that_doesnt_answer_loses_its_order_and_their_own_browser_opens_the_page(school, desk):
    orders = fill_on(school, desk, helped="")
    got = desk.hands.open(told_for(school))
    assert got["how"] == "opened" and len(desk.opened) == 1 and len(orders) == hand_in.FILL_SECONDS * 4
    assert "fill" not in json.loads((school.helper.folder / "orders.json").read_text(encoding="utf-8"))  # and the answer is not left lying in it


def test_only_a_box_at_a_site_read_whole_and_let_in_is_ever_filled(school, desk):
    orders = fill_on(school, desk)
    fills = lambda: desk.hands.look(told_for(school))["places"][0]["fills"]  # noqa: E731
    assert fills()
    for how in ({"version": "0.5.0"}, {"sites": False}, {"paused": True}):
        there(school, **how)
        assert not fills(), how
    there(school, state="fills")
    assert fills()
    school.me = ""
    school.reading["me"] = ""
    (school.helper.folder / "sites" / site_dir(school.site) / "read.json").unlink()
    school.sent()
    assert not fills()  # who was signed in as it was read isn't known
    school.me = "77"
    school.change("Essay draft", submission_types=["discussion_topic"])
    assert not fills()
    school.change("Essay draft", submission_types=["online_upload"])
    assert not fills()
    mine = desk.path.parent / "a.pdf"
    mine.write_bytes(b"%PDF")
    school.change("Essay draft", submission_types=["online_upload", "online_text_entry"])
    assert fills() and desk.hands.open(told_for(school, way=OWN_FILE, path=str(mine)))["how"] == "opened" and orders == []  # a file is never put in for them


def test_an_answer_too_long_to_hand_over_opens_the_page_as_without_the_helper(school, desk):
    orders = fill_on(school, desk)
    assert desk.hands.open(told_for(school, pieces=[{"text": "<" * 40_000}]))["how"] == "opened" and orders == [] and len(desk.opened) == 1


def test_an_order_that_is_old_or_odd_is_never_told_to_the_helper(school):
    order = {"id": "b" * 32, "site": school.site, "course": "3", "assignment": "5", "user": "77", "title": "Essay draft", "says": "Version 2", "html": "<p>x</p>"}
    school.helper.fill(order)
    assert school.program.orders()["fill"]["id"] == "b" * 32
    school.clock.at = NOW + timedelta(seconds=121)
    assert "fill" not in school.program.orders()  # left over from before
    for odd in ({"id": "x"}, {"site": "http://a.test"}, {"course": "3/1"}, {"assignment": ""}, {"user": None}, {"html": ""}, {"html": "x" * 120_001}):
        school.helper.fill({**order, **odd})
        assert "fill" not in school.program.orders(), odd
    school.helper.fill(None)
    school.program.hear({"type": "filled", "id": "b" * 32, "how": "made up"})
    school.program.hear({"type": "filled", "id": "../x", "how": "filled"})
    assert not (school.helper.folder / "filled.json").exists() and school.helper.filled("b" * 32) == ""


def test_where_noir_reads_the_site_another_way_the_helper_is_set_up_to_fill_and_told_to_read_nothing(tmp_path):
    places, helper, _ = home(tmp_path)
    places.connect("canvas", "feed", {"link": LINK})
    hands = HandIns(tmp_path / "h.json", places, now=Clock(), practice=False)
    program = Host(helper.folder, lambda message: None, clock=lambda: said(NOW))
    assert not helper.is_set_up() and hands.switch(True, True)["ok"] and helper.is_set_up() and program.orders()["reads"] is False
    assert "press Let Noir into this site" in helper.status()["steps"][-1]  # as its button there says, where it reads nothing
    assert places.connect("canvas", "browser", {"agreed": True})["ok"] and "reads" not in program.orders() and "press Let Noir read this site" in helper.status()["steps"][-1]  # now it reads too
    places.disconnect("canvas")
    assert helper.is_set_up() and program.orders()["reads"] is False  # disconnected, it still fills: that was a yes of its own
    hands.switch(False)
    assert not helper.is_set_up()  # and with neither, the browsers are no longer told of its program


def test_noir_opened_again_tells_the_helper_again(tmp_path):
    places, helper, _ = home(tmp_path)
    (tmp_path / "h.json").write_text(json.dumps({"fill": {"on": True, "agreed": "2026-12-19T22:00:00Z"}, "opened": []}), encoding="utf-8")
    HandIns(tmp_path / "h.json", places).start()
    assert helper.is_set_up() and places._fills is True
    other, fresh, _ = home(tmp_path / "other")
    HandIns(None, other).start()
    assert not fresh.is_set_up()


# ---------------------------------------------------------------- the window's side of it


def bridge(school, tmp_path, rules=None):
    made = Bridge(SavedWorkspace(tmp_path / "workspace.json"), None, school.places)
    made._rules = AIRules(None, rules or (lambda: []), lambda lines: "")
    made._hand = Desk(school, tmp_path).hands
    return made


def test_the_window_asks_for_each_of_these_by_name(school, tmp_path):
    mine = bridge(school, tmp_path)
    assert mine.hand_in("look", told_for(school))["ok"] and mine.hand_in("pdf", told_for(school))["ok"] and mine.hand_in("open", told_for(school))["ok"]
    assert len(mine.hand_in()["opened"]) == 1 and len(mine.hand_in("back")["opened"]) == 1 and mine.hand_in("drop", {"ids": school.ids("Essay draft")})["opened"] == []
    assert mine.hand_in("fill", {"on": True, "agreed": "yes"})["ok"] is False and mine.hand_in("filled", {"order": ""})["how"] == ""
    assert mine.hand_in("anything", "words")["opened"] == [] and mine.hand_in("open", None)["ok"] is False


def test_a_draft_of_a_course_that_allows_none_is_not_handed_over_whatever_was_pressed(school, tmp_path):
    mine = bridge(school, tmp_path, lambda: [course_says("ENGL 110", ["No AI in what you hand in."])])
    held = mine.hand_in("open", told_for(school))
    assert held["ok"] is False and held["why"] and mine._hand.listing()["opened"] == []
    scan = tmp_path / "my own.pdf"
    scan.write_bytes(b"%PDF")
    assert mine.hand_in("open", told_for(school, way=OWN_FILE, path=str(scan)))["ok"] is True  # their own work is theirs to hand in


def test_what_arrived_is_noted_before_the_page_is_told_the_places_were_read(school, tmp_path):
    mine, order = bridge(school, tmp_path), []
    mine.hand_in("open", told_for(school))
    school.change("Essay draft", submission={"workflow_state": "submitted", "submitted_at": said(NOW + timedelta(minutes=2))})

    class Window:
        def evaluate_js(self, script):
            order.append(mine.hand_in()["opened"][0]["state"])

    mine._window = Window()
    mine._told_places(school.places.listing())
    assert order and order[0] == "in"


def test_a_practice_run_opens_no_page_makes_no_file_and_switches_nothing_on():
    mine = Bridge(SavedWorkspace(None), None, Connections(practice=True))
    listing = mine._connections.connect("canvas", "browser", {"agreed": True})["listing"]
    essay = next(one for one in listing["due"]["items"] if one["title"] == "Essay draft")
    ask = {"ids": [essay["id"]], "pieces": PIECES, "title": "Essay draft", "course": "ENGL 110", "key": "canvas", "way": TYPED}
    got = mine.hand_in("look", ask)
    assert got["ok"] and got["practice"] is True and got["places"][0]["fills"] is False
    assert mine.hand_in("open", ask)["ok"] is False and mine._handing().open(ask) == {"ok": False, "why": hand_in.PRACTICE} and mine.hand_in("pdf", ask) == {"ok": False, "why": hand_in.PRACTICE} and mine.hand_in()["opened"] == []
    assert isinstance(mine._connections.filler(), PracticeHelper)


def test_the_app_keeps_what_was_opened_in_its_own_folder_and_says_it_by_the_clock():
    source = Path(workspace.__file__).read_text(encoding="utf-8")
    assert "HandIns(folder / HANDED, bridge._connections, say=bridge._background.said)" in source and "bridge._hand.start()" in source
