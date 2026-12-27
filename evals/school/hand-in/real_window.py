"""Handing in, in the real window (25 December 2026), to the five pictures the user said "Build it" to.

A made-up student has two drafts: a note their course wants the use of AI said in, and a problem set handed in as a PDF, one question of which
needs a reading only they have. They hand in the first by pasting, the second as a file, come back to Noir, and Home says which arrived and
which didn't. The switch for the browser helper is looked at too.

Real here: the window, the page, the bridge, the connections, concierge/hand_in.py, and the PDF, printed by the browser installed here and read
back by Noir. Made up: the student, the courses, the school (its course site handed over as the browser's helper hands one over, its other
place answered by the tests' stand-in) and the plan's answers, so no plan and no model is asked anything. The clipboard, the browser and the
folder are written down and never touched: the person at this computer keeps what they had copied, and nothing opens on their screen but this
window. The data folder is a temporary one and the password store is memory. The buttons are pressed by script. The pictures are the window's own.

    python evals/school/hand-in/real_window.py [--look]      # about a minute; writes real_window.json and the pictures here, only if every check holds
"""

import importlib.util
import json
import shutil
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rules_window", HERE.parent / "ai-rules" / "real_window.py")  # the play before this one: its window, its pictures and its checks
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.HERE = HERE
js, got, wait_for, check, go, press, picture, report, q = base.js, base.got, base.wait_for, base.check, base.go, base.press, base.picture, base.report, base.q

import webview  # noqa: E402

from concierge.ai_rules import AIRules, practice_reader  # noqa: E402
from concierge.browser import SHIPPED, Helper, MemoryRegistry  # noqa: E402
from concierge.browser.host import Host  # noqa: E402
from concierge.connections import Connections, MemoryKeys, canvas_whole  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.hand_in import HandIns  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402
from tests.test_gradescope_check import SESSION, Site, course_page, row  # noqa: E402

opened, shown, notices, late = [], [], [], [0]
report["the plan was asked"] = 0
NOTE = "Visit a public place at night. In about 40 words, say who was there and why they could be."
SET = ("<ol><li>What does equalising storage cover?</li><li>Find the peak-day demand for an average of 15,000 m<sup>3</sup> a day, and the equalising storage at 22%.</li>"
       "<li>Their tank holds 5,940 m<sup>3</sup>. How far off is it?</li><li>From your Lab 3 reading, how long did your tank take to empty?</li></ol>")
SYLLABUS = {"CIVE 310": base.MEET + "<p>You may use AI on problem sets. Problem sets are handed in on Gradescope.</p>", "URBS 205": base.SYLLABUS["URBS 205"], "ENGL 110": base.SYLLABUS["ENGL 110"]}
FULL = {"CIVE 310": "Urban Water Systems", "URBS 205": "Cities and People", "ENGL 110": "Writing and the Short Story"}
NOTE_DRAFT = [{"part": "The note", "answer": "At 23:30 on a Tuesday about 40 people were still in the main library, most of them alone with a laptop. Two told me home isn't quiet.\n\nThe night bus stops outside, and that is why they can stay."}]
SET_DRAFT = [{"part": "1", "answer": "Equalising storage covers the hours when demand is higher than what the plant sends."},
             {"part": "2", "answer": "**Peak-day demand:**\n\n$$1.5 \\times 15{,}000 = 22{,}500\\ \\text{m}^3$$\n\nEqualising storage is 22% of it: $0.22 \\times 22{,}500 = 4{,}950$ m³."},
             {"part": "3", "answer": "Their tank is too big by $5{,}940 - 4{,}950 = 990$ m³."},
             {"part": "4", "answer": "", "needs_from_you": "your Lab 3 reading", "unsure": True, "why_unsure": "Only you have it."}]
site = Site("https://www.gradescope.com")
windows = []


def stamp(minutes=0):
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def tonight(days):
    return (datetime.now().astimezone() + timedelta(days=days)).replace(hour=23, minute=59, second=0, microsecond=0)


def hand_over(handed=None):
    made, _ = canvas_whole.practice(datetime.now(timezone.utc))
    address, term = made["site"], {key: made["courses"][0][key] for key in ("term", "term_start", "term_end")}
    due = lambda days: tonight(days).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    work = lambda ident, course, name, days, asks, types, **more: {"id": str(ident), "name": name, "description": asks, "due_at": due(days), "points_possible": 10, "submission_types": types, "allowed_attempts": -1,  # noqa: E731
                                                                  "locked_for_user": False, "lock_at": "", "extensions": [], "group": False, "html_url": f"{address}/courses/{course}/assignments/{ident}", "submission": {"workflow_state": "unsubmitted"}, **more}
    todo = {"CIVE 310": [work(21, 1, "Problem set 2", 1, SET, ["external_tool"], tool="https://www.gradescope.com/launch")], "ENGL 110": [work(23, 3, "Essay 1 outline", 4, "<p>One page.</p>", ["online_upload"])],
            "URBS 205": [work(24, 2, "Site note 2", 1, f"<p>{NOTE}</p>", ["online_text_entry", "online_upload"], lock_at=due(1), **({"submission": handed} if handed else {}))]}
    host = Host(base.DATA / "school", lambda message: None, clock=stamp)
    host.hear({"type": "hello", "version": SHIPPED, "sites": [{"site": address, "kind": "canvas", "state": "read", "at": stamp(), "why": ""}]})
    for ident, name in enumerate(SYLLABUS, 1):
        host.hear({"type": "course", "site": address, "course": {"id": str(ident), "name": FULL[name], "code": name, **term, "weighted": False, "syllabus": SYLLABUS[name], "modules": [],
                                                                "enrollments": [{"type": "student", "computed_current_score": {"CIVE 310": 88.4, "URBS 205": 96.1, "ENGL 110": 93.0}[name], "computed_current_grade": "A"}],
                                                                "groups": [{"id": f"{ident}1", "name": "Work", "weight": 0, "assignments": todo[name]}]}})
    host.hear({"type": "read", "site": address, "kind": "canvas", "listed": ["1", "2", "3"], "me": "77"})


class Canned(base.Canned):
    def chat_json(self, model, messages, schema, think=None, **more):
        report["the plan was asked"] += 1
        time.sleep(0.6)
        mine = SET_DRAFT if "equalising" in json.dumps(messages) else NOTE_DRAFT
        return {"parts": [{"rests_on": "what it asks", "needs_from_you": "", "unsure": False, "why_unsure": "", **one} for one in mine], "note": ""}


class Written(base.Written):
    def writer(self, key, stopped=None):
        return Canned()


class Opened:
    def __init__(self, name, address, on_page, on_closed):
        self.on_page = on_page
        windows.append(self)

    def close(self):
        pass

    def show(self):
        pass


SEEN = """JSON.stringify((() => {
  const text = (node) => (node ? node.innerText.trim().replace(/\\s+/g, " ") : "");
  const pane = document.querySelector("#layer .dialog"), box = pane ? pane.getBoundingClientRect() : null;
  const all = (pick, from = document) => [...from.querySelectorAll(pick)].map(text);
  return { route: window.noir.app.route(), head: text(document.querySelector("#content .h-say")), needs: all("#content .needs .row.need"), news: all("#content .news-row"), done: all(".cw-main .hin-done"), due: all("#content .due-row"),
    sheet: pane ? { title: text(pane.querySelector("h2")), facts: all(".hin-facts", pane), bold: all(".hin-facts b", pane), paper: all(".hin-paper > div", pane), goods: all(".hin-good", pane), ways: [...pane.querySelectorAll(".hin-way")].map((one) => [text(one), one.getAttribute("aria-pressed")]),
      holds: all(".hin-q", pane), pages: all(".hin-page > span", pane), leaves: [...pane.querySelectorAll("img.hin-leaf")].map((one) => [one.naturalWidth, one.alt]), says: all(".hin-says", pane), steps: all(".hin-step", pane), offer: all(".hin-offer", pane), told: all(".hin-told li", pane), text: all(".dialog-text", pane),
      note: text(pane.querySelector(".dialog-note")), foot: [...pane.querySelectorAll(".dialog-foot button")].map((one) => [text(one), one.disabled]), inside: box.top >= 0 && box.bottom <= innerHeight && box.left >= 0 && box.right <= innerWidth,
      wide: pane.querySelector(".dialog-body").scrollWidth > pane.querySelector(".dialog-body").clientWidth } : null,
    set: all("#content .set").filter((one) => one.startsWith("Handing in")), copied: window.__copied || [], errors: window.__errors || [], wide: document.documentElement.scrollWidth > document.documentElement.clientWidth, size: [innerWidth, innerHeight] };
})())"""


def seen(window, name):
    report["seen"][name] = got(window, SEEN)
    return report["seen"][name]


def drafted(window, title):
    """The thing's draft, asked for from Home as a student would, read, and checked."""
    go(window, "home")
    before = js(window, "window.noir.store.all('executions').length")
    js(window, "[...document.querySelectorAll('#content .due-row')].find((one) => one.innerText.includes(%s)).querySelectorAll('button').forEach((one) => { if (one.innerText.trim() === 'Draft it') one.click(); })" % q(title))
    wait_for(window, "document.querySelector('#layer .dialog') ? 'yes' : ''")
    press(window, "Draft it", "#layer .dialog")
    base.answered(window, before, 20)
    base.open_thing(window, title)
    press(window, "I've checked it", ".cw-main")


def write(window, words, where):
    js(window, "(() => { const box = document.querySelector(%s); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); })()" % (q(where), q(words)))


def play(window, bridge):
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    # What would go on the clipboard is written down here instead: the person at this computer keeps what they had copied.
    js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message) + ' @ ' + (e.filename || '').split('/').pop() + ':' + e.lineno)); window.addEventListener('unhandledrejection', (e) => window.__errors.push(String(e.reason)));"
               "window.__copied = []; navigator.clipboard.write = async ([item]) => { const said = {}; for (const kind of item.types) said[kind] = await (await item.getType(kind)).text(); window.__copied.push(said); }; navigator.clipboard.writeText = async (text) => { window.__copied.push(text); };")
    can = got(window, "JSON.stringify({ item: typeof ClipboardItem === 'function', html: typeof ClipboardItem === 'function' && (!ClipboardItem.supports || ClipboardItem.supports('text/html')), secure: isSecureContext })")
    check("This window's own browser can copy text with its formatting", can == {"item": True, "html": True, "secure": True}, can)
    wait_for(window, "window.noir.connections.told() && window.noir.connections.told().due.items.length ? 'yes' : ''", 30)
    js(window, "(() => { const s = window.noir.store; window.noir.starter.skipAll(); const c = window.noir.courses; c.missing().forEach((one) => c.make(one, '')); const w = s.all('agents').find((one) => one.capabilities.includes('text')); s.updateAgent(w.id, { model: %s, on: { name: 'Claude Sonnet 5.5', plan: 'your Claude plan', company: 'Anthropic' } }); })()" % q(base.KEY))
    wait_for(window, "(() => { const told = window.noir.rules.told(); return told && told.courses.length === 3 && !told.courses.some((one) => one.reading) ? 'yes' : ''; })()", 30)

    drafted(window, "Site note 2")
    one = seen(window, "the note, checked")
    check("A checked draft has Hand it in", one["done"] == ["You checked this draft. Handing it in is yours to do: Noir opens the page with it ready. Hand it in"], one["done"])
    press(window, "Hand it in", ".cw-main")
    wait_for(window, "document.querySelector('#layer .hin-way') ? 'yes' : ''")
    first = seen(window, "the sheet, before the line on AI")["sheet"]
    check("What the course wants said comes first, and holds the button", first["holds"][0].startswith("URBS 205 wants you to say how you used AI") and first["foot"][-1] == ["Open the hand-in page", True] and first["note"] == "The line on AI first.", first["holds"])
    picture(window, "1a-the-line-first", 0.1)
    press(window, "Add it", "#layer .dialog")
    time.sleep(0.6)
    sheet = seen(window, "the sheet")["sheet"]
    picture(window, "1-before", 0.1)
    check("The sheet says how it stands, shows all that goes, and fits the window", sheet["title"] == "Hand in Site note 2" and "as many times as you like. Nothing is handed in yet." in sheet["facts"][0] and sheet["bold"] == ["tomorrow 23:59"]
          and len(sheet["paper"]) == 2 and "Claude Sonnet 5.5, through Noir" in sheet["paper"][1] and sheet["goods"][1] == "It says how you used AI, as URBS 205 asks." and sheet["ways"][0] == ["Typed into the page", "true"]
          and sheet["foot"][-1] == ["Open the hand-in page", False] and sheet["note"] == "Noir asked Canvas just now." and sheet["inside"] and not sheet["wide"], sheet)
    late[0] = 15  # opened a quarter of an hour ago, so that coming back is worth a word
    press(window, "Open the hand-in page", "#layer .dialog")
    wait_for(window, "document.querySelector('#layer .hin-step') ? 'yes' : ''")
    after = seen(window, "after the press")
    picture(window, "3-paste", 0.1)
    copied = after["copied"][-1] if after["copied"] else {}
    check("The page is opened, the answer is copied with its formatting, and three steps are left", opened == ["https://canvas.practice.example/courses/2/assignments/24#submit"] and copied.get("text/html", "").startswith("<p>At 23:30") and "Noir" not in copied.get("text/plain", "").split("I used")[0]
          and after["sheet"]["title"] == "Your answer is copied" and after["sheet"]["steps"][1] == "2 Click in the box and press Ctrl V." and len(after["sheet"]["steps"]) == 3 and "Want step 2 done for you?" in after["sheet"]["offer"][0], {"opened": opened, "copied": copied, "sheet": after["sheet"]})
    press(window, "Show me how", "#layer .dialog")
    helper = seen(window, "the helper's own sheet")["sheet"]
    picture(window, "2a-the-helper-first", 0.1)
    check("The helper is off until they agree to what it says it does", helper["title"] == "Put my answer in the page for me" and "It can't press Submit. That is always you." in helper["told"] and helper["foot"][-1] == ["Switch it on", True] and helper["inside"], helper)
    press(window, "Not now", "#layer .dialog")

    drafted(window, "Problem set 2")
    drawn = got(window, "JSON.stringify([...document.querySelectorAll('.cw-main .prose')].map((one) => [one.querySelectorAll('.katex').length, one.innerText.includes('$')]))")
    js(window, "document.querySelectorAll('.cw-main .prose')[1].scrollIntoView({ block: 'center' })")
    picture(window, "9-formulas-in-the-draft", 0.1)
    check("The draft's formulas are drawn, and no code of theirs shows", sum(one[0] for one in drawn) == 3 and not any(one[1] for one in drawn), drawn)
    press(window, "Hand it in", ".cw-main")
    began = time.time()
    wait_for(window, "document.querySelectorAll('#layer img.hin-leaf').length ? 'yes' : ''", 30)
    report["seen"]["seconds until the PDF was shown"] = round(time.time() - began, 1)
    time.sleep(0.4)
    file = seen(window, "as a file, with question 4 open")["sheet"]
    picture(window, "4-as-a-file", 0.1)
    check("As a file its real pages are shown, and the question nobody answered holds it", file["ways"] == [["The PDF Noir makes", "true"], ["A file of my own", "false"]] and file["bold"] == ["tomorrow 23:59"], file["ways"])
    check("Each question is on a page of its own, and question 4 is seen to be missing", [one[1] for one in file["leaves"]] == ["Page 1, Question 1", "Page 2, Question 2", "Page 3, Question 3"] and all(one[0] > 400 for one in file["leaves"]) and file["pages"] == ["Page 1", "Page 2", "Page 3", "Not written yet"]
          and file["holds"][0].startswith("Question 4 needs something from you: your Lab 3 reading") and file["note"] == "Question 4 first." and file["foot"][-1] == ["Open Gradescope", True] and file["inside"], file)
    press(window, "Write it", "#layer .dialog")
    write(window, "My tank took 6 minutes 20 seconds to empty.", "#layer .hin-q textarea")
    press(window, "Keep my words", "#layer .dialog")
    wait_for(window, "document.querySelectorAll('#layer img.hin-leaf').length === 4 ? 'yes' : ''", 30)
    file = seen(window, "as a file, whole")["sheet"]
    picture(window, "4b-whole", 0.1)
    check("Written, the PDF is made again with it and the button is free", len(file["leaves"]) == 4 and file["holds"] == [] and file["foot"][-1] == ["Open Gradescope", False] and "version 2" in file["goods"][0], file)
    press(window, "Open Gradescope", "#layer .dialog")
    wait_for(window, "document.querySelector('#layer .hin-step') ? 'yes' : ''")
    after = seen(window, "after the press, as a file")
    picture(window, "4c-left-to-do", 0.1)
    path = Path(after["copied"][-1])
    from concierge.connections import paper  # noqa: E402
    words = paper.page_texts(path)
    check("The file is a real PDF in Noir's own folder, its place is copied, and its folder is the one shown", path.is_file() and path.parent == base.DATA / "hand in" / "CIVE 310" / "version 2" and shown == [path] and len(words) == 4 and "6 minutes 20 seconds" in words[3] and "Lab 3 reading" not in " ".join(words), [str(path), words])
    check("The steps say which page each question is on", "Question 1 on page 1, Question 2 on page 2, Question 3 on page 3, Question 4 on page 4" in after["sheet"]["steps"][2] and "Submit" in after["sheet"]["steps"][3], after["sheet"]["steps"])
    shutil.copy(path, base.MADE / "made-in-the-window.pdf")
    press(window, "Done", "#layer .dialog")

    # They handed in the note and forgot the problem set. The school is read again.
    late[0] = 0
    hand_over({"workflow_state": "submitted", "submitted_at": stamp(-4), "attempt": 1})
    bridge._connections.check(asked=True)
    bridge._told_places(bridge._connections.listing())
    go(window, "home")
    time.sleep(0.8)
    home = seen(window, "home, afterwards")
    picture(window, "5-after")
    row_ = next((one for one in home["needs"] if "handed in yet" in one), "")
    check("Home says what arrived, and what was opened and never handed in", home["news"][0].startswith("Canvas has Site note 2 Handed in today ") and "version 2" in home["news"][0] and row_.startswith("Problem set 2 isn't handed in yet You opened its page ") and "Gradescope still has nothing from you. It is due tomorrow 23:59." in row_
          and "Open it again" in row_ and home["head"].startswith("1 thing needs you."), {"news": home["news"], "needs": home["needs"], "head": home["head"]})
    check("By the clock it is one notice, and the row says it is handed in", [one["title"] for one in notices] == ["Canvas has Site note 2"] and any("Site note 2" in one and "Handed in" in one and "Draft checked" not in one for one in home["due"]), notices)
    base.open_thing(window, "Site note 2")
    done = seen(window, "the note, handed in")
    check("The assignment says so too", done["done"][0].startswith("Canvas has it. Handed in today ") and "version 2." in done["done"][0], done["done"])
    go(window, "home")
    press(window, "Open it again", "#content .needs")
    wait_for(window, "document.querySelector('#layer .hin-way') ? 'yes' : ''")
    check("Open it again leads back to its sheet", seen(window, "opened again")["sheet"]["title"] == "Hand in Problem set 2")

    for name, size in (("6-smaller", (1100, 760)), ("7-smallest", (640, 700))):
        window.resize(*size)
        time.sleep(1.0)
        one = seen(window, f"the sheet at {size[0]} by {size[1]}")
        picture(window, name, 0.05)
        check(f"The sheet fits at {size[0]} by {size[1]}", one["sheet"]["inside"] and not one["sheet"]["wide"] and not one["wide"], [one["size"], one["sheet"]["inside"], one["sheet"]["wide"], one["wide"]])
    js(window, "document.querySelector('#layer .dialog-head button').click()")
    window.resize(1440, 900)
    time.sleep(0.8)
    go(window, "settings")
    one = seen(window, "settings")
    js(window, "[...document.querySelectorAll('#content .set')].find((one) => one.innerText.startsWith('Handing in')).scrollIntoView({ block: 'center' })")
    picture(window, "8-settings")
    check("Settings has the switch, off", len(one["set"]) == 1 and "Off: your answer is copied, and you paste it." in one["set"][0], one["set"])
    check("No error on the page, nothing opened in a real browser, and no plan or model used but the made-up one", one["errors"] == [] and base.links == [] and report["the plan was asked"] == 2, [one["errors"], base.links])


def main():
    hand_over()
    site.terms = [("Fall 2026", [("101", "CIVE 310", "Urban Water Systems")])]
    site.pages = {"/courses/101": course_page(row("Problem set 2", tonight(1).strftime("%Y-%m-%d %H:%M:%S %z"), "No Submission", button=True))}
    bridge = workspace.Bridge(SavedWorkspace(saved_path()))
    bridge.open_link = lambda address: base.links.append(address) or True
    bridge._plans = Written()
    bridge._runtime = Runtime(bridge._tell, plans=bridge._plans)
    places = Connections(base.DATA / "connections.json", keys=MemoryKeys(), get=site.get, helper=Helper(base.DATA / "school", registry=MemoryRegistry()), opener=Opened)
    bridge._connections = places
    if not places.connect("canvas", "browser", {"agreed": True})["ok"] or not places.connect("gradescope", "check", {"address": site.base, "agreed": True})["ok"]:
        raise SystemExit("the made-up places couldn't be connected")
    windows[-1].on_page(f"{site.base}/account", lambda: [{"name": "_gradescope_session", "value": SESSION, "domain": "www.gradescope.com"}])
    for _ in range(60):
        if any(one["key"] == "gradescope" and one["state"]["connected"] for one in places.listing()["connections"]):
            break
        time.sleep(0.25)
    places.check(asked=True)
    rules = bridge._rules = AIRules(base.DATA / "ai_rules.json", places.ai_rules, practice_reader, bridge._ai_read)
    rules.listing()
    for name, answer in {"CIVE 310": "fine", "URBS 205": "say", "ENGL 110": "study"}.items():
        rules.say(name, answer)
    rules.seen()
    bridge._hand = HandIns(base.DATA / "hand_in.json", places, opener=lambda address: opened.append(address) or True, show=shown.append, say=notices.append, now=lambda: datetime.now(timezone.utc) - timedelta(minutes=late[0]), after=())
    window = webview.create_window("Noir, a play of handing in", str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=1440, height=900, min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
    bridge._window = window
    window.events.closed += base.closed.set

    def run():
        try:
            play(window, bridge)
        except Exception as error:  # noqa: BLE001
            check("The play ran to its end", False, repr(error))
        finally:
            if not base.closed.is_set():
                window.destroy()
    webview.start(run)
    report["at"] = stamp()
    whole = all(one["holds"] for one in report["checks"].values()) and all(one["kept"] for one in report["pictures"].values())
    into = HERE if whole and not base.LOOK else base.MADE
    (into / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False).replace(str(base.HOME).replace("\\", "\\\\"), "(a temporary folder)"), encoding="utf-8")
    if into == HERE:
        for name in [*report["pictures"], "made-in-the-window.pdf"]:
            shutil.copy(base.MADE / name, HERE / name)
        shutil.rmtree(base.MADE, ignore_errors=True)
    shutil.rmtree(base.HOME, ignore_errors=True)
    print(f"{sum(one['holds'] for one in report['checks'].values())} of {len(report['checks'])} checks hold. {into}")
    return 0 if whole else 1


if __name__ == "__main__":
    sys.exit(main())
