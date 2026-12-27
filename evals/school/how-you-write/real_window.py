"""How you write, in the real window (25 December 2026), to the four pictures the user said "Build it" to.

A made-up student goes through all of it: Settings says Noir doesn't know how they write; the sheet, where the place's own button
is their yes to listing what they typed there; three things ticked and one a group wrote left out; two drafts of one thing written
at once and chosen between; the page with what was learned; a first draft of a post that goes by it, with where it goes said
before; that draft changed by hand, and a second one changed the same way, which Noir then says it picked up; "Not me"; and all of
it forgotten.

Real here: the window, the page, the bridge, the connections, the engine's own runtime, concierge/writing.py, and the Claude plan
through Anthropic's own app, which is asked for four answers (two short ones to compare, two drafts). Made up: the student, every
word they wrote, the courses, and the school, which is handed over as the browser's helper hands one over; the play answers Noir's
orders as the helper does, typed answers only once Noir says they were agreed to. The data folder is a temporary one and the play's
password store is memory: nobody's real Noir, browser or course is touched, and nothing is opened in a browser. The buttons are
pressed and the boxes filled by script. The pictures are the window's own (PrintWindow), never a piece of the screen.

    python evals/school/how-you-write/real_window.py          # writes real_window.json, the drafts and the pictures here, only if every check holds
    python evals/school/how-you-write/real_window.py --dry    # the same with canned answers and no plan asked; writes nothing here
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
DRY = "--dry" in sys.argv
HOME, MADE = Path(tempfile.mkdtemp(prefix="noir-writing-home-")), Path(tempfile.mkdtemp(prefix="noir-writing-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path[:0] = [str(REPO), str(HERE)]
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

import habits  # noqa: E402  (the trial's own measure, for the record only)
from concierge import plans, writing  # noqa: E402
from concierge.accounts import CLAUDE_CODE  # noqa: E402
from concierge.browser import SHIPPED, Helper, MemoryRegistry  # noqa: E402
from concierge.browser.host import Host, read_json  # noqa: E402
from concierge.connections import Connections, MemoryKeys, canvas_whole  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402
from tests.test_writing import BUS, TREES, WATCH  # noqa: E402

DATA = HOME / "NoirAgents"
DATA.mkdir(parents=True, exist_ok=True)
OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
report = {"dry": DRY, "pictures": {}, "checks": {}, "seen": {}, "asked of the plan": []}
q = json.dumps
closed = threading.Event()
links = []

GROUP = ("Our team proposes a two-stage approach to the culvert at Mill Creek. The first stage clears the inlet and replaces the grate. The second stage widens the barrel from 0.9 to 1.2 metres. "
         "We believe this offers the best balance of cost and safety, and it allows the road to stay open for all but nine days of the work. Subsequent monitoring would be undertaken by the city.")
CANOPY = ("The city wants every neighbourhood to reach 30 percent tree cover in ten years. Is a number like that a good goal for a city to set? Say what you think and why, in about 100 words, "
          "and finish with a question somebody else could answer.")
LIBRARY = ("Read the passage and write a post of 120 to 160 words. Should the library keep its late hours? Say what you think and why, using the passage. "
           "The passage: In September the library began to stay open until 2 in the morning on weekdays. About 310 people a night come in after 11, and 4 in 10 of them say they have nowhere quiet at home. "
           "It costs 96,000 dollars a year, which is what the Saturday hours used to cost: the library now closes at 3 on Saturdays. Two staff a night volunteered for the shift, and a third post is still empty.")
SCOOTERS = ("Read the passage and write a post of 120 to 160 words. Should the city let shared scooters back? Say what you think and why, using the passage. "
            "The passage: The city took shared scooters off the streets last spring after 212 complaints about blocked pavements. Bus rides under a mile rose by 3 percent, and so did car trips. "
            "A company offers to bring 400 back, parked only in painted boxes, and to pay 60,000 dollars a year. Blind residents asked the council to say no unless the boxes are checked every day.")
SHORTER = {"Discussion 6": "Keep the late hours. People use them. About 310 come in after 11. Four in ten have nowhere quiet at home. That settles it for me. The Saturday cut is the bad part. I'd find that money somewhere else.",
           "Discussion 7": "I'd let them back. But only in the boxes. And somebody has to check. The complaints were real. So was the gap they left. Car trips went up. Nobody wanted that. What would make you ride one?"}
CANNED = {"with": "I'm for it, I think. The numbers are better than I expected, and most of the people who come in late don't have anywhere else to go. I don't love what it did to Saturdays though. Who asked them?",
          "without": "The policy is, on balance, justified. It addresses a demonstrable need among residents who lack suitable alternatives, although its cost to weekend users warrants careful consideration by the administration."}


# ------------------------------------------------------------ the made-up school, handed over as the browser's helper hands one over


def day(days):
    return (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


class School:
    def __init__(self):
        self.made, _ = canvas_whole.practice(datetime.now(timezone.utc))
        self.site = self.made["site"]
        term = {key: self.made["courses"][0][key] for key in ("term", "term_start", "term_end")}
        for course in self.made["courses"]:  # the practice run's own made-up answers are left out: this student's are here
            for group in course["groups"]:
                for one in group["assignments"]:
                    (one.get("submission") or {}).pop("typed", None)
        work = lambda ident, course, name, when, asks, typed=None, points=10: {  # noqa: E731
            "id": str(ident), "name": name, "description": f"<p>{asks}</p>", "due_at": day(when), "points_possible": points, "submission_types": ["online_text_entry"], "allowed_attempts": -1, "locked_for_user": False,
            "html_url": f"{self.site}/courses/{course}/assignments/{ident}",
            "submission": {"workflow_state": "graded", "score": 9, "submitted_at": day(when), "typed": [f"<p>{typed}</p>"]} if typed else {"workflow_state": "unsubmitted"}}
        self.made["courses"].insert(0, {"id": "9", "name": "Cities and People", "code": "URBS 205", **term, "weighted": False, "syllabus": "<p>A post every week.</p>", "enrollments": [{"type": "student", "computed_current_score": 96.1, "computed_current_grade": "A"}],
                                        "modules": [], "groups": [{"id": "91", "name": "Discussions", "weight": 0, "assignments": [
                                            work(93, 9, "Discussion 3", -20, "Post about this week's reading on bus lanes.", BUS), work(95, 9, "Discussion 5", -9, CANOPY, TREES),
                                            work(96, 9, "Discussion 6", 4, LIBRARY), work(97, 9, "Discussion 7", 11, SCOOTERS)]}]})
        english = next(one for one in self.made["courses"] if one["code"] == "ENGL 110")
        english["groups"][1]["assignments"].append(work(31, 3, "Reading response 1", -14, "Respond to the story we read this week.", WATCH))
        self.made["courses"].append({"id": "10", "name": "Urban Water Systems", "code": "CIVE 310", **term, "weighted": False, "syllabus": "", "enrollments": [], "modules": [],
                                     "groups": [{"id": "101", "name": "Project", "weight": 0, "assignments": [work(41, 10, "Group proposal", -12, "One proposal a group.", GROUP)]}]})

    def hand_over(self):
        """What the helper would send: with what the student typed only where Noir's orders say they agreed to that."""
        allowed = read_json(DATA / "school" / "orders.json", {}).get("typed") is True
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        host = Host(DATA / "school", lambda message: None, clock=lambda: stamp)
        host.hear({"type": "hello", "version": SHIPPED, "sites": [{"site": self.site, "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
        for course in json.loads(json.dumps(self.made["courses"])):
            for group in course["groups"]:
                for one in group["assignments"]:
                    if not allowed and one.get("submission"):
                        one["submission"].pop("typed", None)
            host.hear({"type": "course", "site": self.site, "course": course})
        host.hear({"type": "read", "site": self.site, "kind": "canvas", "listed": [one["id"] for one in self.made["courses"]]})
        return allowed


school = School()


def answers_orders():
    """The helper's part of the line: when Noir asks for a reading, one is handed over."""
    seen = 0
    while not closed.wait(0.5):
        asked = read_json(DATA / "school" / "orders.json", {}).get("read")
        if isinstance(asked, int) and asked > seen:
            seen = asked
            time.sleep(1.5)
            report["seen"].setdefault("handed over with typed answers", []).append(school.hand_over())


# ------------------------------------------------------------ the plan, with everything it is sent written down


class Kept:
    """The plan's real model, or a canned one, with each question and answer kept for the record."""

    def __init__(self, model, stopped=None):
        self.real, self.stopped = model, stopped

    def __getattr__(self, name):
        if self.real is None:
            return {"model": "canned", "name": "Claude Sonnet 5.5", "sees": True, "last_tokens": (0, 0), "last_reason": "", "last_content": "", "calls": 1}[name]
        return getattr(self.real, name)

    def about(self):
        return self.real.about() if self.real else {"model": "Claude Sonnet 5.5", "plan": "your Claude plan", "company": "Anthropic", "app": "Claude Code", "key": KEY}

    def chat_json(self, model, messages, schema, think=None, **more):
        began = time.time()
        said = messages[1]["content"]
        if self.real is None:
            time.sleep(1.2)
            filled = {"parts": [{"part": "1", "answer": CANNED["with" if "OWN WRITING" in said else "without"], "rests_on": "the passage", "needs_from_you": "", "unsure": False, "why_unsure": ""}], "note": ""}
        else:
            filled = self.real.chat_json(model, messages, schema, think=think, **more)
        report["asked of the plan"].append({"system ends": messages[0]["content"][-420:], "pieces": said.count("OWN WRITING, A SAMPLE"), "the group's text in it": GROUP[:60] in said,
                                            "seconds": round(time.time() - began, 1), "read and written": list(self.last_tokens), "answer": "\n\n".join(one.get("answer", "") for one in filled.get("parts", []))})
        return filled


class Written(plans.Plans):
    def writer(self, key, stopped=None):
        return Kept(None if DRY else super().writer(key, stopped), stopped)

    def state(self, key):
        return {"ok": True, "why": "", "name": "Claude Sonnet 5.5", "plan": "your Claude plan", "company": "Anthropic", "app": "Claude Code"} if DRY else super().state(key)


book = Written()
if DRY:
    KEY = f"{CLAUDE_CODE}:canned"
else:
    book.use(CLAUDE_CODE, True)  # in this play's own temporary Noir
    KEY = next(one["key"] for plan in book.listing(True)["plans"] if plan["id"] == CLAUDE_CODE for one in plan["models"] if "Sonnet" in one["name"])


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
  return { route: window.noir.app.route(), sets: all("#content .set").slice(0, 2), title: text(document.querySelector("#content h1")), learn: all("#content .learn"), off: all("#content .own-off"), foot: all("#content .own-foot button"),
    dialog: pane ? { title: text(pane.querySelector("h2")), rows: [...pane.querySelectorAll(".own-row")].map((row) => [text(row.querySelector("b")), row.querySelector("input").checked]), offers: [...pane.querySelectorAll(".cw-offer")].map(text), foot: [...pane.querySelectorAll(".dialog-foot button")].map((b) => text(b) + (b.disabled ? " (off)" : "")),
      note: text(pane.querySelector(".dialog-note")), body: text(pane.querySelector(".dialog-body")), pair: [...pane.querySelectorAll(".own-pair > div")].map((one) => [...one.querySelectorAll("div p")].map(text).join("\\n\\n")), fits: box.top >= 0 && box.bottom <= innerHeight && box.left >= 0 && box.right <= innerWidth } : null,
    parts: [...document.querySelectorAll(".cw-detail .cw-part")].map((p) => [text(p.querySelector(".cw-sure")), p.querySelector(".prose") ? p.querySelector(".prose").innerText.trim() : ""]), picked: all(".cw-detail .picked"),
    quiet: all(".cw-detail p.part-quiet"), errors: window.__errors || [], wide: document.documentElement.scrollWidth > document.documentElement.clientWidth, size: [innerWidth, innerHeight] };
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


def draft(window, title):
    """One press of Draft it on the assignment, its question answered yes, and the draft that comes."""
    js(window, f"window.noir.app.noticed(window.noir.connections.told().due.items.find((one) => one.title === {q(title)}).id)")  # as a pressed notice does
    time.sleep(0.9)
    wait_for(window, f"(() => {{ const head = document.querySelector('.cw-detail h2'); return head && head.innerText.trim() === {q(title)} ? 'yes' : ''; }})()")
    time.sleep(1.0)  # what it asks comes a moment after the page
    report["seen"][f"tabs of {title}"] = [got(window, "JSON.stringify([...document.querySelectorAll('.cw-tabs button')].map((one) => one.innerText.trim()))"), press(window, "The draft", ".cw-tabs")]
    before = js(window, "window.noir.store.all('executions').length")
    first = press(window, "Draft it", ".cw-detail")
    if first != "pressed":
        first = press(window, "Answer them", ".cw-detail")
    report["seen"][f"pressed for {title}"] = [first, got(window, "document.querySelector('.cw-detail') ? document.querySelector('.cw-detail').innerText.slice(0, 900) : ''"), got(window, "[...document.querySelectorAll('.toast')].map((one) => one.innerText).join(' / ')")]
    question = seen(window, f"the question before {title}")["dialog"]
    if question:
        press(window, "Draft it", "#layer .dialog")
    wait_for(window, f"(() => {{ const all = window.noir.store.all('executions'); return all.length > {before} && all[all.length - 1].ended ? 'yes' : ''; }})()", 15 if DRY else 150)
    time.sleep(0.8)
    run = got(window, "(() => { const all = window.noir.store.all('executions'), run = all[all.length - 1]; return JSON.stringify({ state: run.state, error: run.error, steps: run.steps.map((one) => one.text), sent: (run.plan || {}).sent || [], plan: run.plan }); })()")
    report["seen"][f"the run of {title}"] = run
    return question, run


def rewrite(window, title):
    press(window, "Rewrite this part", ".cw-detail")
    js(window, "(() => { const box = document.querySelector('.cw-detail textarea'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); })()" % q(SHORTER[title]))
    return press(window, "Keep my words", ".cw-detail")


def play(window, bridge):
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message) + ' @ ' + (e.filename || '').split('/').pop() + ':' + e.lineno)); window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason && e.reason.stack || e.reason)));")
    wait_for(window, "window.noir.connections.told() && window.noir.connections.told().due.items.length ? 'yes' : ''", 30)
    js(window, "(() => { const s = window.noir.store; window.noir.starter.skipAll(); const w = s.all('agents').find((one) => one.capabilities.includes('text')); s.updateAgent(w.id, { model: %s, on: { name: 'Claude Sonnet 5.5', plan: 'your Claude plan', company: 'Anthropic' } });"
               " const c = window.noir.courses; c.missing().forEach((one) => c.make(one, '')); })()" % q(KEY))
    time.sleep(0.8)
    go(window, "home")
    home = got(window, "document.querySelector('#content').innerText.includes('typed at Canvas')")
    go(window, "settings")
    one = seen(window, "settings, nothing known")
    picture(window, "1-settings")
    check("Settings leads with it, and Home says nothing of it", one["sets"][0].startswith("How you write Noir doesn't know how you write yet, so drafts sound like the AI.") and home is False, one["sets"][0])

    # ---- the sheet, the yes to listing what they typed, and what they tick
    press(window, "Show Noir how")
    time.sleep(0.6)
    bare = seen(window, "the sheet before the yes")["dialog"]
    orders = read_json(DATA / "school" / "orders.json", {})
    press(window, "List them", "#layer .dialog")
    listed = wait_for(window, "document.querySelectorAll('#layer .own-row').length >= 4 ? 'yes' : ''", 40)
    time.sleep(0.6)
    full = seen(window, "the sheet with what they typed")["dialog"]
    check("nothing they typed is listed or handed over before their yes, and it is after", bare["rows"] == [] and len(bare["offers"]) == 1 and orders.get("typed") is not True and listed and full["offers"] == []
          and report["seen"]["handed over with typed answers"][-1] is True, {"before": bare["rows"], "after": full["rows"]})
    check("nothing is ticked for them", full["foot"] == ["Cancel", "Use these (off)"] and not any(on for _, on in full["rows"]) and sorted(name for name, _ in full["rows"]) == ["Discussion 3 URBS 205", "Discussion 5 URBS 205", "Group proposal CIVE 310", "Reading response 1 ENGL 110"])
    for name in ("Discussion 3", "Discussion 5", "Reading response 1"):
        js(window, "[...document.querySelectorAll('#layer .own-row')].find((row) => row.innerText.includes(%s)).querySelector('input').click()" % q(name))
    time.sleep(0.4)
    ticked = seen(window, "three ticked")["dialog"]
    picture(window, "2-which-did-you-write", 0.05)
    check("the sheet says what leaves, and fits", ticked["foot"] == ["Cancel", "Use these 3"] and ticked["note"].startswith("Up to 3 of the ones you tick go to Anthropic with each post or essay Noir drafts.") and "2 calls on your Claude plan" in ticked["note"] and ticked["fits"], ticked["note"])

    # ---- two drafts, and which one sounds like them
    press(window, "Use these 3", "#layer .dialog")
    waiting = seen(window, "while the two are written")["dialog"]
    wait_for(window, "document.querySelector('#layer .own-pair') || !document.querySelector('#layer .dialog') || document.querySelector('#layer .bad') ? 'yes' : ''", 180)
    time.sleep(0.6)
    pair = seen(window, "the two drafts")["dialog"]
    picture(window, "3-which-is-you", 0.05)
    order = list(bridge._own_words._pair["order"])
    mine = "\n".join((BUS, WATCH))  # what went along: the one it answers is left out
    report["the pair"] = {"which was which, kept from the page": order, "apart from the student (0 is the same)": {which: habits.apart(text, "\n".join((BUS, TREES, WATCH))) for which, text in zip(order, pair["pair"])},
                          "words a sentence": {which: habits.measure(text)["words a sentence"] for which, text in zip(order, pair["pair"])}, "the student's own": habits.measure("\n".join((BUS, TREES, WATCH)))["words a sentence"]}
    sent = report["asked of the plan"][:2]
    check("two drafts of something they did before, one with two of their pieces and one with none", "answered Discussion 5 twice" in pair["body"] and sorted(one["pieces"] for one in sent) == [0, 2] and pair["fits"] and waiting["foot"] == ["Stop"] and len(mine) > 0,
          {"asked": [one["pieces"] for one in sent], "seconds": [one["seconds"] for one in sent]})
    page_knows = got(window, "document.documentElement.outerHTML.includes('without') && /\"with\"/.test(document.querySelector('#layer').innerHTML)")
    check("the page isn't told which is which", page_knows is False and not any(one["the group's text in it"] for one in sent))
    press(window, "This one sounds like me", "#layer .dialog", order.index("with"))
    time.sleep(0.8)
    now = seen(window, "the page once they chose")
    picture(window, "4-how-you-write")
    check("picked the one with their work: it is on, and the page shows it", now["route"] == "writing" and now["off"] == [] and len(now["learn"]) == 3 and bridge._own_words.listing()["on"] is True, now["learn"])

    # ---- a draft that goes by it
    question, run = draft(window, "Discussion 6")
    picture(window, "5-a-draft")
    first = seen(window, "the first draft")
    check("the question before a course's first draft says what goes along", question and "So that it sounds like you, with a post or an essay up to 3 things you wrote go along." in question["body"], question and question["body"])
    check("the draft went by three pieces, and says so", run["state"] == "review" and sum("(written by you)" in one for one in run["sent"]) == 3 and any(one.startswith("Written to sound like you, from 3 things you wrote.") for one in first["quiet"])
          and any(one.startswith("Goes by how you write: Discussion 5, Discussion 3, Reading response 1") for one in run["steps"]), {"sent": run["sent"], "quiet": first["quiet"]})
    kept = [rewrite(window, "Discussion 6")]
    once = seen(window, "changed once")
    _, run2 = draft(window, "Discussion 7")
    kept.append(rewrite(window, "Discussion 7"))
    time.sleep(0.8)
    twice = seen(window, "changed the same way again")
    picture(window, "6-picked-up")
    learned = bridge._own_words.listing()["habits"]
    check("changed once teaches nothing yet; the second time is said under the part", kept == ["pressed", "pressed"] and once["picked"] == [] and run2["state"] == "review" and any("you made the sentences shorter again, so drafts will keep them short" in one for one in twice["picked"]), {"picked": twice["picked"], "habits": [one["says"] for one in learned]})
    go(window, "writing")
    page = seen(window, "the page with what was learned")
    picture(window, "7-what-noir-learned")
    texts = report["asked of the plan"]
    check("four answers were asked of the plan, and the group's text went with none", len(texts) == 4 and not any(one["the group's text in it"] for one in texts), [{key: one[key] for key in ("pieces", "seconds", "read and written")} for one in texts])

    # ---- smaller windows
    for width, height, name in ((1100, 760, "8-smaller"), (640, 560, "9-smallest")):
        window.resize(width, height)
        time.sleep(1.0)
        small = seen(window, f"at {width} by {height}")
        picture(window, name)
        check(f"nothing runs off the side at {width} by {height}", small["wide"] is False, small["size"])
    press(window, "Add more")
    time.sleep(0.6)
    fits = seen(window, "the sheet in the smallest window")["dialog"]
    check("the sheet fits the smallest window", fits["fits"], fits["foot"])
    press(window, "Cancel", "#layer .dialog")
    window.resize(1440, 900)
    time.sleep(0.8)

    # ---- taken off, kept through a restart, and forgotten
    before = len(page["learn"])
    press(window, "Not me")
    time.sleep(0.5)
    after = seen(window, "one habit taken off")
    again = writing.Writing(DATA / writing.FILE_NAME, None).listing()
    check("Not me takes it off, and what is kept on disk says the same", len(after["learn"]) == before - 1 and again == bridge._own_words.listing() and len(again["habits"]) == len(learned) - 1)
    press(window, "Forget all of it")
    press(window, "Forget all of it", "#layer .dialog")
    time.sleep(0.8)
    gone = seen(window, "forgotten")
    disk = (DATA / writing.FILE_NAME).read_text(encoding="utf-8")
    check("forgotten: the page and the file hold nothing of it", gone["learn"] == [] and BUS[:30] not in disk and "Discussion" not in disk)
    everything = got(window, "JSON.stringify({ errors: window.__errors })")
    check("no error on the page, and nothing opened in a browser", everything["errors"] == [] and links == [], everything["errors"])


def main():
    school.hand_over()
    bridge = workspace.Bridge(SavedWorkspace(saved_path()))
    bridge._plans = book
    bridge._runtime = Runtime(bridge._tell, plans=book)
    bridge._connections = Connections(path=DATA / "connections.json", keys=MemoryKeys(), helper=Helper(DATA / "school", registry=MemoryRegistry(), here=True, python="python"))
    assert bridge._connections.connect("canvas", "browser", {"agreed": True})["ok"]
    # As a Canvas connected before today stands: read whole, and with no yes yet to listing what they typed.
    bridge._connections._state["canvas"]["terms_agreed"] = 1
    bridge._connections._write_file()
    bridge._connections._let_typed()
    school.hand_over()
    bridge._connections.check("canvas")
    bridge._own_words = writing.Writing(DATA / writing.FILE_NAME, book, bridge._connections.typed)
    bridge.open_link = lambda url: links.append(url) or True
    bridge._connections.watch(bridge._told_places)
    threading.Thread(target=answers_orders, daemon=True).start()
    window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=1440, height=900, min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
    bridge._window = window
    window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)

    def run():
        try:
            play(window, bridge)
        except Exception as error:  # noqa: BLE001 - whatever stopped the play is what the record says
            import traceback

            report["stopped"] = "".join(traceback.format_exception(error))[-2500:]
        finally:
            closed.set()
            bridge._connections.stop()
            window.destroy()

    window.events.closed += closed.set
    webview.start(run)
    seen_bad = {name: one.get("seen") for name, one in report["checks"].items() if not one["holds"]}
    names = [name for name, one in report["checks"].items() if not one["holds"]]
    print(json.dumps(seen_bad, indent=1, ensure_ascii=False)[:3000])
    whole = not report.get("stopped") and not names and all(one["kept"] for one in report["pictures"].values())
    (MADE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    if whole and not DRY:
        for file in MADE.glob("*.png"):
            shutil.copyfile(file, HERE / file.name)
        shutil.copyfile(MADE / "real_window.json", HERE / "real_window.json")
    print(json.dumps({"whole": whole, "not holding": names, "pictures": {name: one["kept"] for name, one in report["pictures"].items()}, "stopped": report.get("stopped", ""), "made": str(MADE)}, indent=1, ensure_ascii=False))
    return 0 if whole else 1


if __name__ == "__main__":
    sys.exit(main())
