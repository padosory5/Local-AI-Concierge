"""Drafts that are always asked for, and Noir by the clock, in the real window (24 December 2026).

The user, offered drafts that start by themselves: "Always ask me first". This play runs Noir's own start (`workspace.main`) on a
temporary data folder and goes through what was built for that: the window closed for the first time, which asks; the icon by the
clock and the notices Windows shows from it; a new assignment told of while the window is closed, and the press on its notice; one
press on Home for its draft, with what goes where said once for the course; the next one with nothing said; Noir started a second
time while its window is closed; Settings' two switches; then Noir started as Windows would start it, with no window; and quitting.

Real here: the window, the page, the bridge, the connections, the engine's own runtime, the icon and its notices, a second program
starting Noir. Made up: the school (the practice run's course site, handed over as the browser's helper hands one over), the plan's
answers (tests/test_plan_runs.Writer: no plan's app is started and nothing is sent), and Windows' registry, which is memory, so
nothing of this computer's start-up is changed. The X, a click on the icon and a press on a notice are the messages Windows itself
sends for them. Whether a notice was drawn on the screen can't be seen from here: only that Windows took it.

    python evals/school/ask-first/real_window.py     # writes real_window.json and its pictures here, only if every check holds
"""
import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PART = sys.argv[1] if len(sys.argv) > 3 else ""  # "--first", or "--again": the second start, as Windows would make it, on what the first left
AGAIN = PART == "--again"
HOME = Path(sys.argv[2]) if PART else Path(tempfile.mkdtemp(prefix="noir-ask-first-home-"))
MADE = Path(sys.argv[3]) if PART else Path(tempfile.mkdtemp(prefix="noir-ask-first-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

import concierge.connections as connections  # noqa: E402
import concierge.execution as execution  # noqa: E402
import concierge.plans as plans  # noqa: E402
from concierge.browser import Helper, MemoryRegistry  # noqa: E402
from concierge.browser.host import Host  # noqa: E402
from concierge.connections import canvas_whole  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace import background  # noqa: E402
from tests.test_execution import Model  # noqa: E402
from tests.test_plan_runs import ABOUT, Plans as MadeUpPlans, Writer  # noqa: E402

DATA = HOME / "NoirAgents"
DATA.mkdir(parents=True, exist_ok=True)
NOW = datetime.now(timezone.utc)
OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
KEY = "codex:practice-model"  # the practice run's made-up plan model
FIRST, SECOND, LONG = "Problem set 10", "Problem set 11", "Problem set 12: rates of change, optimisation and everything from chapter 9"
report = {"pictures": {}, "checks": {}, "seen": {}, "notices": []}
q = json.dumps
closed, go_on = threading.Event(), threading.Event()
desks, bridges = [], []
RealConnections, RealRuntime, RealPlans, RealStart = connections.Connections, execution.Runtime, plans.Plans, webview.start


# ---------------------------------------------------------------- what is made up


class Desk(background.Desk):
    """Windows' own desk, but for its registry, which is memory (kept in a file of this play's, for its second start)."""

    kept = MADE / "registry.json"

    def __init__(self, app_id):
        super().__init__(app_id)
        desks.append(self)

    def _all(self):
        return json.loads(self.kept.read_text("utf-8")) if self.kept.exists() else {}

    def read(self, key, name):
        return self._all().get(f"{key}|{name}", "")

    def write(self, key, name, value):
        self.kept.write_text(json.dumps({**self._all(), f"{key}|{name}": value}), "utf-8")

    def erase(self, key, name):
        self.kept.write_text(json.dumps({one: value for one, value in self._all().items() if one != f"{key}|{name}"}), "utf-8")

    def notify(self, title, text):
        super().notify(title, text)  # Windows took it, or this raised
        report["notices"].append([title, text])


class Played(workspace.Bridge):
    """The window's real bridge, but that an address is never opened."""

    def __init__(self, saved):
        super().__init__(saved)
        bridges.append(self)

    def open_link(self, link):
        report["seen"].setdefault("opened", []).append(link)
        return True


def write_it(messages, schema):
    go_on.wait(60)  # held until the play has closed the window
    return {"parts": [{"part": "1", "answer": "f'(x) = 2x cos x − x² sin x, by the product rule.", "rests_on": "question 1's own function", "needs_from_you": "", "unsure": False, "why_unsure": ""},
                      {"part": "2", "answer": "It holds 140 m³ after 30 hours, since 500 − 12 × 30 = 140.", "rests_on": "question 2's own figures", "needs_from_you": "", "unsure": False, "why_unsure": ""}], "note": ""}


class School:
    """The practice run's course site, read whole and handed over as the helper in the browser hands one over."""

    def __init__(self):
        self.made, _ = canvas_whole.practice(NOW)

    def put_up(self, name, number, days):
        self.made["courses"][1]["groups"][0]["assignments"].append({
            "id": number, "name": name, "due_at": (NOW + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"), "points_possible": 20, "submission_types": ["online_upload"], "allowed_attempts": -1,
            "description": "<p>Show your working.</p><ol><li>Find the derivative of x<sup>2</sup> cos x.</li><li>A tank holds 500 m<sup>3</sup> and drains at 12 m<sup>3</sup> an hour. When does it hold 140 m<sup>3</sup>?</li></ol>",
            "html_url": f"https://canvas.practice.example/courses/2/assignments/{number}", "locked_for_user": False, "submission": {"workflow_state": "unsubmitted"}})

    def grade(self, name, score):
        one = next(each for course in self.made["courses"] for group in course["groups"] for each in group["assignments"] if each["name"] == name)
        one["submission"] = {"workflow_state": "graded", "score": score, "submitted_at": NOW.strftime("%Y-%m-%dT%H:%M:%SZ")}

    def hand_over(self):
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.made["read"] = stamp
        host = Host(DATA / "school", lambda message: None, clock=lambda: stamp)
        host.hear({"type": "hello", "version": "0.4.0", "sites": [{"site": self.made["site"], "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
        for one in self.made["courses"]:
            host.hear({"type": "course", "site": self.made["site"], "course": one})
        host.hear({"type": "read", "site": self.made["site"], "kind": "canvas", "listed": [one["id"] for one in self.made["courses"]]})


school = School()


def places(opener=None):
    made = RealConnections(path=DATA / "connections.json", keys=connections.MemoryKeys(), helper=Helper(DATA / "school", registry=MemoryRegistry(), here=True, python="python"), opener=opener)
    if not AGAIN:
        school.hand_over()
        assert made.connect("canvas", "browser", {"agreed": True})["ok"]
    return made


class OnThePractice(Writer):
    def about(self):
        return {**ABOUT, "key": KEY}


class PracticePlans(RealPlans):
    def __init__(self):
        super().__init__(practice=True)


connections.Connections = places
plans.Plans = PracticePlans
execution.Runtime = lambda tell, plans=None: RealRuntime(tell, ollama=Model(), look_up=None, web_allowed=lambda: False, plans=MadeUpPlans(OnThePractice(form=write_it)))
background.Desk, workspace.Bridge = Desk, Played


# ---------------------------------------------------------------- how it is looked at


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


def until(holds, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        if holds():
            return True
        time.sleep(0.1)
    return False


def check(name, holds, seen=None):
    report["checks"][name] = {"holds": bool(holds), **({"seen": seen} if seen is not None else {})}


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


def handle(window):
    return window.native.Handle.ToInt64()


def on_screen(window):
    return bool(ctypes.windll.user32.IsWindowVisible(ctypes.c_void_p(handle(window))))


def post(to, message, wparam, lparam):
    ctypes.windll.user32.PostMessageW(ctypes.c_void_p(to), message, ctypes.c_void_p(wparam), ctypes.c_void_p(lparam))


def close(window):
    post(handle(window), 0x0112, 0xF060, 0)  # WM_SYSCOMMAND, SC_CLOSE: what the X, Alt+F4 and the taskbar's own Close send


def icon():
    return desks[-1]._icon


def on_icon(what):
    """What Windows sends the icon's own window: 0x0202 for a click on it, 0x0405 for a press on its notice."""
    post(icon()._hwnd, 0x0400 + 11, 0, what)


LOOK = """JSON.stringify((() => { const text = (node) => (node ? node.innerText.trim().replace(/\\s+/g, " ") : ""), all = (one, from = document) => [...from.querySelectorAll(one)];
  const layer = document.querySelector("#layer"), page = document.querySelector("#content");
  return { route: window.noir.app.route(), dialog: layer.hidden ? "" : text(layer), dialogButtons: layer.hidden ? [] : all("button", layer).map(text).filter(Boolean),
    news: all(".news-with").map((one) => [text(one.querySelector(".news-what")), all(".btn", one).map(text)]),
    rows: Object.fromEntries(all(".due-row").map((one) => [text(one.querySelector(".due-title")).split(" New")[0], { noir: text(one.querySelector(".noir")), buttons: all(".btn", one).map((each) => each.textContent.trim()) }])),
    open: text(document.querySelector("h2.cw-title, .cw-body h2, .cw-main h2, h2")), tabs: all(".cw-tab").map((one) => `${text(one)}${one.classList.contains("on") ? " (on)" : ""}`), parts: all(".cw-part-body, .cw-qa").length,
    toast: text(document.querySelector("#toast, .toast")), wide: document.documentElement.scrollWidth > innerWidth + 1 || page.scrollWidth > page.clientWidth + 1,
    cut: all(".news-with, .set-line").filter((one) => one.getBoundingClientRect().right > innerWidth + 1 || [...one.children].some((kid) => kid.getBoundingClientRect().right > one.getBoundingClientRect().right + 1)).length,
    lines: all(".set-line").map((one) => [text(one.querySelector("span")), one.querySelector("input").checked, one.querySelector("input").disabled]) }; })())"""


def look(window, name=""):
    at = got(window, LOOK)
    if name:
        report["seen"][name] = at
    return at


def press(window, words, within, about=""):
    done = js(window, f"""(() => {{ const node = [...document.querySelectorAll({q(within)})].filter((one) => one.textContent.includes({q(about)})).flatMap((one) => [...one.querySelectorAll("button")]).find((one) => one.textContent.trim() === {q(words)} && !one.disabled);
      if (node) node.click(); return Boolean(node); }})()""")
    time.sleep(0.5)
    return done


def drafts(window):
    return got(window, 'JSON.stringify(window.noir.store.all("tasks").filter((one) => one.draft).map((one) => [one.about.title, one.status]))')


def ready(window):
    assert until(lambda: js(window, "Boolean(window.noir && window.noir.store && window.noir.store.isReady() && window.noir.connections.told())"))
    js(window, "window.__errors = []; window.addEventListener('error', (event) => window.__errors.push(String(event.message))); window.addEventListener('unhandledrejection', (event) => window.__errors.push(String(event.reason))); true")


# ---------------------------------------------------------------- the play


def first(window):
    ready(window)
    # What is the user's own to do, done as their own presses would leave it: the introduction read, and Writer set to a model of a plan.
    js(window, f"""window.noir.starter.skipAll(); window.noir.store.updateAgent(window.noir.store.all("agents").find((one) => one.capabilities.includes("text")).id, {{ model: {q(KEY)}, on: {{ name: "A made-up model", plan: "your ChatGPT plan", company: "OpenAI" }} }}); true""")
    time.sleep(0.5)
    check("nothing is by the clock before the user was asked", icon() is None and not (DATA / background.FILE_NAME).exists())

    # 1. The window is closed for the first time.
    close(window)
    asked = until(lambda: look(window)["dialog"])
    at = look(window, "closed for the first time")
    check("closed for the first time, the window stays and asks once", asked and on_screen(window) and at["dialog"].startswith("Keep Noir running by the clock?") and at["dialogButtons"][-2:] == ["Close Noir", "Keep it running"], at["dialog"])
    picture(window, "1-closing-asks", 0.0)
    press(window, "Keep it running", "#layer")
    check("kept: the window is gone from the screen and the icon is by the clock", until(lambda: not on_screen(window)) and until(lambda: icon() is not None and icon().visible), json.loads((DATA / background.FILE_NAME).read_text("utf-8")))

    # 2. Work is posted while it is closed.
    school.put_up(FIRST, "20", 6)
    school.hand_over()
    until(lambda: report["notices"])
    check("new work is told of once, by the clock, with nothing drafted", [one[0] for one in report["notices"]] == [f"{FIRST} was posted"] and report["notices"][0][1].startswith("MATH 240, due ") and drafts(window) == [], report["notices"][:])
    on_icon(0x0405)
    check("the press on the notice opens Noir at that assignment", until(lambda: on_screen(window)) and until(lambda: look(window)["route"] == "coursework") and look(window)["open"] == FIRST, look(window, "the notice pressed")["open"])

    # 3. One press on Home. The course has no Space yet, and it is the first draft there.
    js(window, "window.noir.app.go('home')")
    at = look(window, "home")
    check("Home says it was posted, with its draft one press away", at["news"][0] == [f"{FIRST} was posted", ["Draft it"]] and at["rows"][FIRST]["buttons"][0] == "Draft it", at["news"])
    picture(window, "2-home-draft-it")
    press(window, "Draft it", ".news-with", FIRST)
    until(lambda: look(window)["dialog"])
    space = look(window)["dialog"]
    press(window, "Make it", "#layer")
    until(lambda: "Nothing is handed in" in look(window)["dialog"])
    said = look(window, "the first draft in a course")["dialog"]
    picture(window, "3-what-goes-where-said-once", 0.0)
    check("a course with no Space is asked about, and what goes where is said before the first draft", space.startswith("Make a Space for MATH 240?") and "They go to OpenAI" in said and "After this, Draft it starts at once in MATH 240." in said and drafts(window) == [], [space, said])
    press(window, "Draft it", "#layer")
    check("the yes starts it, and Home says so", until(lambda: look(window)["rows"][FIRST]["noir"] == "Being drafted") and look(window, "being drafted")["route"] == "home" and len(drafts(window)) == 1, drafts(window))

    # 4. The window is closed while it is written.
    close(window)
    hidden = until(lambda: not on_screen(window))
    go_on.set()
    until(lambda: len(report["notices"]) > 1)
    check("closed again it asks nothing, and the draft's end is told of", hidden and report["notices"][-1] == [f"A first draft of {FIRST} is waiting", "Open Noir to check it. Nothing was handed in."], report["notices"][1:])
    on_icon(0x0405)
    until(lambda: on_screen(window) and look(window)["parts"])
    at = look(window, "the draft")
    check("that notice opens the draft, which waits to be checked", at["open"] == FIRST and any("(on)" in one and "draft" in one.lower() or "Questions (on)" == one for one in at["tabs"]) and at["parts"] >= 2 and drafts(window) == [[FIRST, "review"]], [at["tabs"], at["parts"], drafts(window)])
    picture(window, "4-the-draft-from-its-notice")

    # 5. The next one in that course, with a grade beside it.
    close(window)
    until(lambda: not on_screen(window))
    school.put_up(SECOND, "21", 5)
    school.grade("Problem set 9", 18.5)
    school.hand_over()
    until(lambda: len(report["notices"]) > 2)
    told = report["notices"][-1]
    check("work and a grade at once are one notice, with no score in it", told == ["1 new and 1 grade posted", f"{SECOND} (MATH 240) and Problem set 9 (MATH 240)."] and "18.5" not in json.dumps(report["notices"]), told)
    on_icon(0x0202)
    until(lambda: on_screen(window))
    js(window, "window.noir.app.go('home')")
    press(window, "Draft it", ".news-with", SECOND)
    check("the next draft in that course is one press, with nothing asked", until(lambda: len(drafts(window)) == 2) and look(window, "the next draft")["dialog"] == "", drafts(window))
    until(lambda: look(window)["rows"][SECOND]["noir"] == "Draft ready")
    picture(window, "5-home-with-both-drafts")

    # 6. Noir started a second time while its window is closed: another program, by its own real start.
    close(window)
    until(lambda: not on_screen(window))
    done = subprocess.run([sys.executable, "-c", "import sys; from concierge.ui import workspace; sys.exit(workspace.main([]))"], cwd=REPO, env={**os.environ, "LOCALAPPDATA": str(HOME)}, capture_output=True, text=True, timeout=60)
    check("started a second time, Noir's own window comes back and no other opens", done.returncode == 0 and until(lambda: on_screen(window)), done.stderr[-300:])

    # 7. Settings.
    js(window, "window.noir.app.go('settings')")
    until(lambda: look(window)["lines"])
    before = look(window)["lines"]
    js(window, 'document.querySelectorAll(".set-line input")[1].click()')
    check("Settings turns on starting with Windows, off until then", before == [["Keep Noir running by the clock", True, False], ["Start with Windows", False, False]] and until(lambda: look(window)["lines"][1][1] and "start-noir.pyw" in Desk.read(desks[-1], background.RUN_KEY, background.NAME)), [before, look(window)["lines"], Desk.read(desks[-1], background.RUN_KEY, background.NAME).replace(str(HOME), "<home>").replace(str(REPO), "<noir>")])
    js(window, 'document.querySelector(".set-lines").scrollIntoView({ block: "center" })')
    picture(window, "6-settings")

    # 8. A narrower window, with something posted that isn't drafted yet and has a long name. The window is in front of nobody or of the user: told of or not, it is on Home.
    school.put_up(LONG, "22", 6)
    school.hand_over()
    js(window, "window.noir.app.go('home')")
    until(lambda: any(LONG in one[0] for one in look(window)["news"]))
    sizes = {}
    for width, height in ((1100, 760), (640, 560)):
        window.resize(width, height)
        for route in ("home", "settings"):
            js(window, f"window.noir.app.go({q(route)})")
            time.sleep(0.5)
            at = look(window)
            sizes[f"{route} at {width} by {height}"] = not at["wide"] and not at["cut"] and (at["news"] == [[f"{LONG} was posted", ["Draft it"]]] if route == "home" else len(at["lines"]) == 2)
        js(window, "window.noir.app.go('home')")
        time.sleep(0.4)
        js(window, 'document.querySelector(".news-with").scrollIntoView({ block: "center" })')
        picture(window, f"{7 if width > 700 else 8}-home-at-{width}-by-{height}", 0.4)
    check("in a smaller window nothing of it runs off the side", all(sizes.values()), sizes)
    check("no error on the page, and nothing was opened in a browser", not got(window, "JSON.stringify(window.__errors)") and "opened" not in report["seen"], got(window, "JSON.stringify(window.__errors)"))
    quits(window)


def quits(window):
    """Quit Noir, by the icon's own menu."""
    item = [one for one in icon().menu.items if one.text == "Quit Noir"][0]
    item(icon())
    check("Quit on the icon ends the window", closed.wait(10))


def again(window):
    ready(window)
    time.sleep(1.5)
    check("started with Windows, there is the icon and no window", not on_screen(window) and until(lambda: icon() is not None and icon().visible))
    check("what was told of before isn't told again", report["notices"] == [], report["notices"])
    check("what was drafted is still there, waiting", sorted(drafts(window)) == [[FIRST, "review"], [SECOND, "review"]], drafts(window))
    on_icon(0x0202)
    check("a click on the icon opens the window", until(lambda: on_screen(window)))
    picture(window, "9-opened-from-the-icon")
    # Switched off in Settings, closing the window ends Noir again.
    js(window, "window.noir.app.go('settings')")
    until(lambda: look(window)["lines"])
    js(window, 'document.querySelectorAll(".set-line input")[0].click()')
    off = until(lambda: look(window)["lines"][0][1] is False and icon() is None and not (DATA / background.STARTER).exists())
    check("switched off, the icon goes and Windows starts Noir no more", off and icon() is None and Desk.read(desks[-1], background.RUN_KEY, background.NAME) == "" and not (DATA / background.STARTER).exists(), look(window)["lines"])
    check("no error on the page", not got(window, "JSON.stringify(window.__errors)"), got(window, "JSON.stringify(window.__errors)"))
    close(window)
    check("and closing the window ends Noir, unasked", closed.wait(10))


def play():
    window = bridges[-1]._window
    window.events.closed += closed.set
    try:
        (again if AGAIN else first)(window)
        report["ran to its end"] = True
    except Exception as error:
        import traceback

        report["error"], report["trace"] = repr(error), traceback.format_exc()
        if not closed.is_set():
            bridges[-1]._background.leave()


def one_start(part: str) -> dict:
    """One start of Noir in a program of its own, as each really is: a copy that has ended holds nothing the next one needs."""
    done = subprocess.run([sys.executable, str(Path(__file__).resolve()), part, str(HOME), str(MADE)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    try:
        return json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"checks": {}, "pictures": {}, "notices": [], "error": f"{part} said nothing: {done.stderr[-3000:]}"}


if PART:
    webview.start = lambda debug=False: RealStart(play)
    report["ended with"] = workspace.main(["--quiet"] if AGAIN else [])
    print(json.dumps(report, ensure_ascii=False))
    sys.exit(0)

began = time.time()
parts = {"the first start": one_start("--first"), "started as Windows starts it": one_start("--again")}
# Switched off by then: a start Windows still had in hand ends at once, with no window.
third = subprocess.run([sys.executable, "-c", "import sys, webview; webview.create_window = None; from concierge.ui import workspace; sys.exit(workspace.main(['--quiet']))"], cwd=REPO, env={**os.environ, "LOCALAPPDATA": str(HOME)}, capture_output=True, text=True, timeout=60)
check("started with Windows once more after it was switched off, Noir ends at once", third.returncode == 0, third.stderr[-300:])

checks = {**{name: one for part in parts.values() for name, one in part["checks"].items()}, **report["checks"]}
pictures = {name: one for part in parts.values() for name, one in part["pictures"].items()}
whole = all(part.get("ran to its end") for part in parts.values()) and all(one["holds"] for one in checks.values()) and all(one["kept"] for one in pictures.values())
kept = {"every check holds": whole, "seconds in all": round(time.time() - began, 1), "checks": checks, "pictures": pictures, "notices": {name: part["notices"] for name, part in parts.items()}, "seen": parts["the first start"].get("seen")}
if whole:
    for old in HERE.glob("[1-9]-*.png"):
        old.unlink()
    for file in sorted(MADE.glob("*.png")):
        shutil.copyfile(file, HERE / file.name)
    (HERE / "real_window.json").write_text(json.dumps(kept, indent=1, ensure_ascii=False).replace(json.dumps(str(HOME))[1:-1], "<home>"), encoding="utf-8")
print(json.dumps({"fails": {name: one for name, one in checks.items() if not one["holds"]}}, indent=1, ensure_ascii=False)[:6000])
print(json.dumps({"checks": len(checks), "held": sum(one["holds"] for one in checks.values()), "pictures": {name: [one["kept"], one["share in the page's own colours"]] for name, one in pictures.items()},
                  "errors": [[part.get("error"), part.get("trace")] for part in parts.values()], "seconds": kept["seconds in all"]}, indent=1, ensure_ascii=False))
print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {MADE}")
shutil.rmtree(HOME, ignore_errors=True)
sys.exit(0 if whole else 1)
