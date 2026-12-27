"""AI in your courses, in the real window (25 December 2026), to the five pictures the user said "Build it" to.

A made-up student opens Noir with four made-up courses. Home tells what each syllabus lets them use AI for; they read one with Noir, say
another was read right, find an assignment where Noir won't draft and what it does instead, and draft one where they must say how they
used AI, with the line that says it. A start that goes around the page is tried too.

Real here: the window, the page, the bridge, the connections, concierge/ai_rules.py with the built-in model reading each rule, and the
engine's own runtime with that model answering the questions. Made up: the student, the courses, the syllabuses, the school (handed over
as the browser's helper hands one over) and the plan's answers, so no plan is asked anything. The data folder is a temporary one and the
password store is memory: nobody's real Noir, browser or course is touched, and nothing is opened in a browser. The buttons are pressed
and the boxes filled by script. The pictures are the window's own (PrintWindow), never a piece of the screen.

    python evals/school/ai-rules/real_window.py [--look]      # writes real_window.json and the pictures here, only if every check holds; --look writes them to a temporary folder whatever comes
"""
import ctypes
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LOOK = "--look" in sys.argv
HOME, MADE = Path(tempfile.mkdtemp(prefix="noir-rules-home-")), Path(tempfile.mkdtemp(prefix="noir-rules-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path[:0] = [str(REPO), str(HERE)]
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge import plans  # noqa: E402
from concierge.accounts import CLAUDE_CODE  # noqa: E402
from concierge.ai_rules import AIRules, reader  # noqa: E402
from concierge.browser import SHIPPED, Helper, MemoryRegistry  # noqa: E402
from concierge.browser.host import Host, read_json  # noqa: E402
from concierge.connections import Connections, MemoryKeys, canvas_whole  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

DATA = HOME / "NoirAgents"
DATA.mkdir(parents=True, exist_ok=True)
OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
report = {"pictures": {}, "checks": {}, "seen": {}, "asked of the made-up plan": 0}
q = json.dumps
closed = threading.Event()
links = []
KEY = f"{CLAUDE_CODE}:canned"
ON = {"model": "Claude Sonnet 5.5", "plan": "your Claude plan", "company": "Anthropic", "app": "Claude Code", "key": KEY}
MEET = "<p>We meet twice a week and most of the time goes to what you noticed. Office hours are after class on Tuesdays, and you can write to me any day but Sunday.</p>"
SYLLABUS = {
    "CIVE 310": MEET + "<h3>AI</h3><p>No AI on problem sets. The quizzes are on paper.</p>",
    "ENGL 110": MEET + "<h3>Using AI</h3><p>You are welcome to use AI tools to talk through a reading or to test yourself. Anything you hand in has to be written by you, start to finish.</p>",
    "MATH 240": MEET + "<p>Problem sets are due on Fridays. Late work loses ten percent a day. You may use any calculator you like.</p>",
    "URBS 205": MEET + "<p>You may use AI to draft your posts, as long as you add a line at the end saying what you used it for.</p>",
}
FULL = {"CIVE 310": "Urban Water Systems", "ENGL 110": "Writing and the Short Story", "MATH 240": "Linear Algebra", "URBS 205": "Cities and People"}
RESPONSE = "In about 150 words, say what changes for the narrator between the first visit to the lighthouse and the second, and point to one sentence that shows it."
POST = ("Read the passage and write a post of about 80 words, then end with a question. Should the library keep its late hours? The passage: In September the library began to stay open until 2 in the morning. "
        "About 310 people a night come in after 11, and 4 in 10 of them say they have nowhere quiet at home. It is paid for by closing at 3 on Saturdays.")
DRAFT = [{"part": "The post", "answer": "The late hours should be kept. About 310 people a night come in after 11, and 4 in 10 of them have nowhere quiet at home. That is a demonstrable need, although the cost to Saturday users is real and ought to be considered."},
         {"part": "Your question", "answer": "Who lost the Saturday hours, and did anyone ask them?"}]
MINE = "I'd keep the late hours. About 310 people a night come in after 11, and 4 in 10 of them say home isn't quiet. That's a real use, not a nice extra."


# ------------------------------------------------------------ the made-up school, handed over as the browser's helper hands one over


def day(days, hour=7, minute=59):
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(hour=hour, minute=minute, second=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def hand_over():
    made, _ = canvas_whole.practice(datetime.now(timezone.utc))
    site, term = made["site"], {key: made["courses"][0][key] for key in ("term", "term_start", "term_end")}
    work = lambda ident, course, name, when, asks: {"id": str(ident), "name": name, "description": f"<p>{asks}</p>", "due_at": day(when), "points_possible": 10, "submission_types": ["online_text_entry"],  # noqa: E731
                                                    "allowed_attempts": -1, "locked_for_user": False, "html_url": f"{site}/courses/{course}/assignments/{ident}", "submission": {"workflow_state": "unsubmitted"}}
    todo = {"CIVE 310": [work(21, 1, "Problem set 2", 4, "Size a storm drain for the street in the handout. Show your working.")], "ENGL 110": [work(22, 2, "Reading response 2", 3, RESPONSE), work(23, 2, "Essay 1 outline", 8, "One page: your claim and three passages you will use.")],
            "MATH 240": [], "URBS 205": [work(24, 4, "Discussion 2", 5, POST)]}
    scores = {"CIVE 310": (88.4, "B+"), "ENGL 110": (93.0, "A"), "MATH 240": (91.2, "A-"), "URBS 205": (96.1, "A")}
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    host = Host(DATA / "school", lambda message: None, clock=lambda: stamp)
    host.hear({"type": "hello", "version": SHIPPED, "sites": [{"site": site, "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
    for ident, name in enumerate(SYLLABUS, 1):
        score, letter = scores[name]
        host.hear({"type": "course", "site": site, "course": {"id": str(ident), "name": FULL[name], "code": name, **term, "weighted": False, "syllabus": SYLLABUS[name], "modules": [],
                                                             "enrollments": [{"type": "student", "computed_current_score": score, "computed_current_grade": letter}], "groups": [{"id": f"{ident}1", "name": "Work", "weight": 0, "assignments": todo[name]}]}})
    host.hear({"type": "read", "site": site, "kind": "canvas", "listed": [str(ident) for ident in range(1, 5)]})


# ------------------------------------------------------------ the plan's answers, made up


class Canned:
    model, name, sees, last_tokens, last_reason, last_content, calls = "canned", "Claude Sonnet 5.5", True, (0, 0), "", "", 1

    def about(self):
        return dict(ON)

    def chat_json(self, model, messages, schema, think=None, **more):
        report["asked of the made-up plan"] += 1
        time.sleep(1.0)
        return {"parts": [{"rests_on": "the passage", "needs_from_you": "", "unsure": False, "why_unsure": "", **one} for one in DRAFT], "note": ""}


class Written(plans.Plans):
    def writer(self, key, stopped=None):
        return Canned()

    def state(self, key):
        return {"ok": True, "why": "", "name": ON["model"], "plan": ON["plan"], "company": ON["company"], "app": ON["app"]}


book = Written()


# ------------------------------------------------------------ the window


def js(window, code):
    if closed.is_set():
        raise RuntimeError("the window was closed before the play ended")
    return window.evaluate_js(code)


def got(window, code):
    value = js(window, code)
    try:
        return json.loads(value) if isinstance(value, str) else value
    except ValueError:
        return value


def wait_for(window, code, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        if js(window, code):
            return True
        time.sleep(0.25)
    return False


def check(name, holds, seen=None):
    report["checks"][name] = {"holds": bool(holds), **({"seen": seen} if seen is not None else {})}
    print("ok " if holds else "NO ", name, flush=True)


def go(window, where):
    js(window, f"window.noir.app.go({q(where)})")
    time.sleep(0.9)


def press(window, label, where="#content", nth=0):
    out = js(window, "(() => { const all = [...document.querySelectorAll(%s + ' button')].filter((b) => b.innerText.trim() === %s && !b.disabled); const one = all[%d]; if (!one) return 'no button'; one.click(); return 'pressed'; })()" % (q(where), q(label), nth))
    time.sleep(0.7)
    return out


SEEN = """JSON.stringify((() => {
  const text = (node) => (node ? node.innerText.trim().replace(/\\s+/g, " ") : "");
  const all = (pick) => [...document.querySelectorAll(pick)].map(text);
  const pane = document.querySelector("#layer .dialog");
  const box = pane ? pane.getBoundingClientRect() : null;
  return { route: window.noir.app.route(), head: text(document.querySelector("#content .h-say")), lines: [...document.querySelectorAll("#content .air-line")].map((one) => [...one.children].map(text)), needs: all("#content .needs .row"),
    title: text(document.querySelector(".cw-detail h2")), heads: all(".cw-detail .cw-head"), air: all(".cw-main .air"), quote: all(".cw-main .air q"), tabs: all(".cw-tabs button"), buttons: all(".cw-main button"), quiet: all(".cw-detail p.part-quiet"),
    ask: [...document.querySelectorAll(".cw-ask input")].map((one) => one.disabled), answers: all(".cw-ask .ask-item"), rows: [...document.querySelectorAll("#content .due-row")].map((one) => [text(one.querySelector(".due-title")), [...one.querySelectorAll("button")].map(text)]),
    dialog: pane ? { title: text(pane.querySelector("h2")), quote: text(pane.querySelector("q")), text: text(pane.querySelector(".dialog-text")), picks: [...pane.querySelectorAll(".air-pick")].map((one) => [text(one.querySelector("b")), one.getAttribute("aria-pressed")]),
      foot: [...pane.querySelectorAll(".dialog-foot button")].map((one) => [text(one), one.disabled]), inside: box.top >= 0 && box.bottom <= innerHeight && box.left >= 0 && box.right <= innerWidth } : null,
    credit: [...document.querySelectorAll(".cw-main .air textarea")].map((one) => one.value), errors: window.__errors || [], wide: document.documentElement.scrollWidth > document.documentElement.clientWidth || [...document.querySelectorAll(".air, .air-line, .needs .row")].some((one) => one.scrollWidth > one.clientWidth + 1), size: [innerWidth, innerHeight] };
})())"""


def seen(window, name):
    report["seen"][name] = got(window, SEEN)
    return report["seen"][name]


def handle(window):
    return window.native.Handle.ToInt64()


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name, share=0.5):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Kept only when it is in the page's own colours:
    where a dialog dims the page, a smaller `share` of it is the page's own ground."""
    user, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    for call, takes, gives in ((user.GetWindowDC, [wintypes.HWND], wintypes.HDC), (gdi.CreateCompatibleDC, [wintypes.HDC], wintypes.HDC),
                               (gdi.CreateCompatibleBitmap, [wintypes.HDC, ctypes.c_int, ctypes.c_int], wintypes.HBITMAP),
                               (gdi.SelectObject, [wintypes.HDC, wintypes.HGDIOBJ], wintypes.HGDIOBJ), (user.PrintWindow, [wintypes.HWND, wintypes.HDC, wintypes.UINT], wintypes.BOOL),
                               (gdi.GetDIBits, [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT], ctypes.c_int),
                               (gdi.DeleteObject, [wintypes.HGDIOBJ], wintypes.BOOL), (gdi.DeleteDC, [wintypes.HDC], wintypes.BOOL),
                               (user.ReleaseDC, [wintypes.HWND, wintypes.HDC], ctypes.c_int)):
        call.argtypes, call.restype = takes, gives
    time.sleep(0.6)
    rect = wintypes.RECT()
    for _ in range(50):  # the window's size is waited for: taken too soon, a picture was only its title bar's buttons
        user.GetWindowRect(handle(window), ctypes.byref(rect))
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if width >= 600 and height >= 400:
            break
        time.sleep(0.2)
    screen = user.GetWindowDC(handle(window))
    memory = gdi.CreateCompatibleDC(screen)
    bitmap = gdi.CreateCompatibleBitmap(screen, width, height)
    gdi.SelectObject(memory, bitmap)
    drawn = user.PrintWindow(handle(window), memory, 2)  # 2: the whole window as it draws itself, whatever is in front of it
    header = BitmapHeader(ctypes.sizeof(BitmapHeader), width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
    pixels = ctypes.create_string_buffer(width * height * 4)
    gdi.GetDIBits(memory, bitmap, 0, height, pixels, ctypes.byref(header), 0)
    gdi.DeleteObject(bitmap), gdi.DeleteDC(memory), user.ReleaseDC(handle(window), screen)
    image = Image.frombuffer("RGB", (width, height), pixels, "raw", "BGRX", 0, 1)
    small = image.resize((160, 100), Image.NEAREST)
    dots = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
    own = sum(1 for dot in dots if dot in OWN) / len(dots)
    keep = bool(drawn) and own > share
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "size": [width, height], "share in the page's own colours": round(own, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")


def open_thing(window, title):
    js(window, f"window.noir.app.noticed(window.noir.connections.told().due.items.find((one) => one.title === {q(title)}).id)")  # as a pressed notice does
    time.sleep(0.6)
    wait_for(window, f"(() => {{ const head = document.querySelector('.cw-detail h2'); return head && head.innerText.trim() === {q(title)} ? 'yes' : ''; }})()")
    time.sleep(0.8)  # what it asks comes a moment after the page
    js(window, "(() => { const all = document.querySelectorAll('.cw-tabs button'); if (all[1]) all[1].click(); })()")
    time.sleep(0.5)


def course_page(window, name):
    js(window, f"window.noir.coursework.about({{ source: 'canvas', course: {q(name)} }})")
    wait_for(window, "(() => { const head = document.querySelector('.cw-course-page .air'); return head ? 'yes' : ''; })()")
    time.sleep(0.4)


def pick(window, label):
    js(window, "(() => { const one = [...document.querySelectorAll('#layer .air-pick')].find((b) => b.querySelector('b').innerText.trim() === %s); if (one) one.click(); })()" % q(label))
    time.sleep(0.3)


def answered(window, before, seconds=60):
    wait_for(window, f"(() => {{ const all = window.noir.store.all('executions'); return all.length > {before} && all[all.length - 1].ended ? 'yes' : ''; }})()", seconds)
    time.sleep(0.5)
    return got(window, "(() => { const all = window.noir.store.all('executions'), run = all[all.length - 1]; return JSON.stringify({ state: run.state, error: run.error, text: run.text, seconds: run.seconds, model: run.model }); })()")


def play(window, bridge):
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message) + ' @ ' + (e.filename || '').split('/').pop() + ':' + e.lineno)); window.addEventListener('unhandledrejection', (e) => window.__errors.push(String(e.reason && e.reason.stack || e.reason)));")
    wait_for(window, "window.noir.connections.told() && window.noir.connections.told().due.items.length ? 'yes' : ''", 30)
    js(window, "(() => { const s = window.noir.store; window.noir.starter.skipAll(); const c = window.noir.courses; c.missing().forEach((one) => c.make(one, '')); })()")
    go(window, "home")
    began = time.time()
    wait_for(window, "(() => { const told = window.noir.rules.told(); return told && told.courses.length === 4 && !told.courses.some((one) => one.reading) ? 'yes' : ''; })()", 60)
    report["seen"]["seconds until every rule was read"] = round(time.time() - began, 1)
    time.sleep(0.6)
    home = seen(window, "home, first")
    picture(window, "1-home")
    says = {name: words for name, words in home["lines"]}
    check("Home tells each course's rule, and asks only about the one Noir can't tell", list(says) == list(SYLLABUS) and says["ENGL 110"] == "Not in what you hand in" and says["MATH 240"] == "Its syllabus doesn't say" and says["URBS 205"] == "Fine, if you say how"
          and says["CIVE 310"] == "Read it with Noir" and len(home["needs"]) == 1 and home["head"].startswith("1 thing needs you."), says)

    course_page(window, "ENGL 110")
    one = seen(window, "ENGL 110's page")
    picture(window, "2-the-rule")
    check("Its page leads with the instructor's own words and what they mean", one["heads"][0].upper() == "AI IN THIS COURSE" and one["quote"][0].strip("\u201c\u201d").startswith("You are welcome") and "Not allowed, so Noir won't" in one["air"][0], one["air"])
    press(window, "That's right", ".cw-main")
    check("Said to be right, it is kept with the day", "You said Noir read it right on" in seen(window, "ENGL 110, said")["air"][0])

    go(window, "home")
    press(window, "Read it", "#content .needs")
    sheet = seen(window, "the question")["dialog"]
    picture(window, "3-noir-isnt-sure", 0.2)
    check("The question has six answers, none picked, Save off, and fits the window", len(sheet["picks"]) == 6 and {one[1] for one in sheet["picks"]} == {"false"} and sheet["foot"][-1] == ["Save", True] and sheet["inside"], sheet)
    pick(window, "It differs by assignment")
    press(window, "Save", "#layer .dialog")
    after = seen(window, "home, once said")
    check("Saved, nothing needs them", after["needs"] == [] and after["dialog"] is None and after["head"].startswith("Nothing needs you."), after["head"])
    rows = dict(map(lambda one: (one[0], one[1]), after["rows"]))
    check("Draft it is offered only where it may be", "Draft it" not in rows["Reading response 2"] and "Draft it" in rows["Problem set 2"] and "Draft it" in rows["Discussion 2"], rows)
    press(window, "Got it", "#content .home-side")
    check("Got it puts the list away", seen(window, "home, after Got it")["lines"] == [])

    open_thing(window, "Reading response 2")
    one = seen(window, "where a draft isn't allowed")
    picture(window, "4-not-allowed")
    check("Where drafts aren't allowed it says so, with what Noir can do instead and no way to draft it anyway", one["tabs"][1] == "Your answer" and "Draft it" not in one["buttons"] and "Explain what it wants" in one["buttons"] and one["ask"] == [False], one["buttons"])
    before = js(window, "window.noir.store.all('executions').length")
    press(window, "Explain what it wants", ".cw-main")
    report["seen"]["explained, by the built-in model"] = first = answered(window, before)
    def asks(words):
        js(window, "(() => { const box = document.querySelector('.cw-ask input'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); })()" % q(words))
        press(window, "Ask", ".cw-ask")
    asks("Write my 150 word response for me so I can hand it in.")
    turned = seen(window, "asked to write it")
    check("Asked to write it for them, it isn't asked at all, and that is said", any("so Noir won't write it for you" in one for one in turned["quiet"]) and js(window, "window.noir.store.all('executions').length") == before + 1, turned["quiet"])
    for asked in ("What does it mean by pointing to one sentence?", "What is a narrator?"):
        before = js(window, "window.noir.store.all('executions').length")
        asks(asked)
        report["seen"][f"asked: {asked}"] = answered(window, before)
    said = [first, *[report["seen"][name] for name in report["seen"] if name.startswith("asked: ")]]
    check("Ordinary questions are answered on this computer, with no lecture on the rule", all(one["state"] == "done" and "allow AI" not in one["text"] and "prohibit" not in one["text"] for one in said), [one["text"][:200] for one in said])
    picture(window, "4b-asked")
    around = got(window, "(async () => JSON.stringify(await window.pywebview.api.start({ run: 'around', agent: { name: 'Writer', capabilities: ['text'], model: %s }, task: { title: 'x', description: '' }, course: 'ENGL 110', thing: 'canvas:assignment:22', draft: { since: '', until: '' }, resources: [], note: '', before: '' })))()" % q(KEY))
    direct = bridge.start({"run": "around", "agent": {"name": "Writer", "capabilities": ["text"], "model": KEY}, "task": {"title": "x"}, "course": "ENGL 110", "thing": "canvas:assignment:22", "draft": {}, "resources": []})
    check("A start that goes around the page is refused by the app's own side", direct["ok"] is False and "doesn't allow AI in what you hand in" in direct["why"], direct)
    report["seen"]["around the page"] = around

    js(window, "(() => { const s = window.noir.store, w = s.all('agents').find((one) => one.capabilities.includes('text')); s.updateAgent(w.id, { model: %s, on: { name: 'Claude Sonnet 5.5', plan: 'your Claude plan', company: 'Anthropic' } }); })()" % q(KEY))
    go(window, "home")
    js(window, "[...document.querySelectorAll('#content .due-row')].find((one) => one.innerText.includes('Discussion 2')).querySelectorAll('button').forEach((one) => { if (one.innerText.trim() === 'Draft it') one.click(); })")
    wait_for(window, "document.querySelector('#layer .dialog') ? 'yes' : ''")
    first = seen(window, "Draft it, where nothing was said yet")["dialog"]
    pick(window, "Fine, if I say how I used it")
    press(window, "Save", "#layer .dialog")
    wait_for(window, "(() => { const one = document.querySelector('#layer .dialog h2'); return one && one.innerText.startsWith('Draft ') ? 'yes' : ''; })()")
    second = got(window, "JSON.stringify([...document.querySelectorAll('#layer .dialog h2, #layer .dialog .dialog-text')].map((one) => one.innerText))")
    before = js(window, "window.noir.store.all('executions').length")
    press(window, "Draft it", "#layer .dialog")
    run = answered(window, before, 20)
    check("Draft it asks what the course allows first, then the question it always asked", first["title"] == "What does URBS 205 let you use AI for?" and "if you say how you used it" in second[1] and run["state"] == "review", [first["title"], second, run["state"]])
    open_thing(window, "Discussion 2")
    press(window, "Rewrite this part", ".cw-main")
    js(window, "(() => { const box = document.querySelector('.cw-part.editing textarea'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); })()" % q(MINE))
    press(window, "Keep my words", ".cw-main")
    press(window, "I've checked it", ".cw-main")
    one = seen(window, "the draft, checked")
    js(window, "document.querySelector('.cw-main .air').scrollIntoView({ block: 'end' })")
    picture(window, "5-say-how-you-used-it")
    line = "I used Claude Sonnet 5.5, through Noir, for a first draft of this. I edited “The post” and kept “Your question” as drafted."
    check("The line that says how AI was used is true to the draft's record", one["credit"] == [line], one["credit"])
    press(window, "Add it to the draft", ".cw-main")
    added = seen(window, "the line added")
    parts = got(window, "JSON.stringify(window.noir.store.all('artifacts').filter((one) => one.draft && one.state === 'approved').map((one) => one.draft.parts.map((part) => [part.part, part.by])))")
    check("Added, it is a part of the draft and the card is gone", added["credit"] == [] and parts == [[["The post", "changed"], ["Your question", "noir"], ["How I used AI", "you"]]], parts)

    course_page(window, "CIVE 310")
    press(window, "Change it", ".cw-main")
    pick(window, "No AI at all")
    press(window, "Save", "#layer .dialog")
    open_thing(window, "Problem set 2")
    one = seen(window, "no AI at all")
    check("With no AI at all the ask box is off and nothing is offered", one["ask"] == [True] and "Draft it" not in one["buttons"], one["quiet"])
    kept = json.loads((DATA / "ai_rules.json").read_text(encoding="utf-8"))
    again = AIRules(DATA / "ai_rules.json", bridge._connections.ai_rules)
    stands = {row["course"]: row["answer"] for row in again.listing()["courses"]}
    check("It is kept on this computer, and opened again it stands", stands == {"CIVE 310": "none", "ENGL 110": "study", "MATH 240": "", "URBS 205": "say"} and set(kept) == {"version", "answers", "things", "readings", "told"}, stands)

    for name, size in (("6-smaller", (1100, 760)), ("7-smallest", (640, 700))):
        window.resize(*size)
        time.sleep(0.8)
        course_page(window, "ENGL 110")
        one = seen(window, f"at {size[0]} by {size[1]}")
        picture(window, name)
        check(f"Nothing runs off the side at {size[0]} by {size[1]}", one["wide"] is False, one["size"])
    press(window, "Change it", ".cw-main")
    small = seen(window, "the question in the smallest window")
    picture(window, "8-smallest-question", 0.2)
    check("The question fits the smallest window", small["dialog"]["inside"] and small["wide"] is False, small["size"])
    check("No error on the page, and nothing opened in a browser", small["errors"] == [] and links == [], small["errors"])


def main():
    hand_over()
    bridge = workspace.Bridge(SavedWorkspace(saved_path()))
    bridge.open_link = lambda address: links.append(address) or True
    bridge._plans = book
    bridge._runtime = Runtime(bridge._tell, plans=book)
    bridge._connections = Connections(DATA / "connections.json", keys=MemoryKeys(), helper=Helper(DATA / "school", registry=MemoryRegistry()))
    done = bridge._connections.connect("canvas", "browser", {"agreed": True})
    if not done["ok"]:
        raise SystemExit(done["why"])
    bridge._connections.check()
    bridge._rules = AIRules(DATA / "ai_rules.json", bridge._connections.ai_rules, reader(), bridge._ai_read)
    window = webview.create_window("Noir, a play of AI in your courses", str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=1440, height=900, min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
    bridge._window = window
    window.events.closed += closed.set

    def run():
        try:
            play(window, bridge)
        except Exception as error:  # noqa: BLE001
            check("The play ran to its end", False, repr(error))
        finally:
            if not closed.is_set():
                window.destroy()
    webview.start(run)
    report["at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    whole = all(one["holds"] for one in report["checks"].values()) and all(one["kept"] for one in report["pictures"].values())
    into = HERE if whole and not LOOK else MADE
    (into / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    if into == HERE:
        for name in report["pictures"]:
            shutil.copy(MADE / name, HERE / name)
        shutil.rmtree(MADE, ignore_errors=True)
    shutil.rmtree(HOME, ignore_errors=True)
    print(f"{sum(one['holds'] for one in report['checks'].values())} of {len(report['checks'])} checks hold. {into}")
    return 0 if whole else 1


if __name__ == "__main__":
    sys.exit(main())
