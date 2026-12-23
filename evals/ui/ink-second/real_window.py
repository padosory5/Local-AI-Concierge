"""The second pass at the Ink look, in the real window (22 December 2026).

The user, shown the window beside the still they chose, asked for: Settings' own pages as words across its top
(Settings, Agents, History, Connections), Workspace back in the side list, their standing grade, and screens
that look like the still. This play opens a practice window and photographs each screen.

A practice window, put together the way `python -m concierge.ui.workspace --practice` puts it together: the
real page, the real bridge, and a practice Connections whose Canvas and Gradescope are made up, so nothing is
fetched, nothing is kept and the computer's password store is never touched. The data folder is a temporary one.

No model and no plan is asked anything. So that a draft and a job can be seen, this play's bridge says tasks can
be started and answers a start with the events the real engine tells for a draft whose plan is a stand-in (the
one tests/test_drafting.py uses): the made-up draft is the engine's own form of one, and nothing is sent anywhere.

The window is asked for its own picture at each screen (PrintWindow, never a piece of the screen). A picture is
kept only when it is in the page's own colours. Links are written down, not opened.

    python evals/ui/ink-second/real_window.py     # writes real_window.json and its pictures here, only if every check holds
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
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
HOME = Path(tempfile.mkdtemp(prefix="noir-ink2-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-ink2-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace  # noqa: E402
from tests.test_drafting import ASKS, GOOD, asked, drafted, lectures, part  # noqa: E402
from tests.test_task_material import note  # noqa: E402

OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
TABS = ["Home", "Assignments", "Workflow", "Workspace", "Settings"]
WORDS = ["Settings", "Agents", "Skills", "History", "Connections"]
PLAN = {"model": "codex:practice-model", "on": {"name": "A made-up model", "plan": "your ChatGPT plan", "company": "OpenAI"}}
report = {"pictures": {}, "checks": {}, "seen": {}}
q = json.dumps
closed = threading.Event()
links = []

# The events of one draft, told by the real engine with a stand-in for the plan: three parts, one of them unsure.
PARTS = [GOOD[0], GOOD[1], part("3", "It holds the fire flow for as long as a fire lasts.", "Lecture 9", "the fire's duration, from your own lab notes", True, "The lecture doesn't say how long a fire lasts.")]
_, _, EVENTS = drafted(asked([note("Instructions", ASKS), lectures(Path(tempfile.mkdtemp(prefix="noir-ink2-lectures-")))]), parts=PARTS, note_="Part 3 needs your own lab notes.")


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


SEEN = """JSON.stringify((() => {
  const all = (pick) => [...document.querySelectorAll(pick)].map((one) => one.innerText.trim());
  const one = (pick) => (document.querySelector(pick) || { innerText: "" }).innerText.trim();
  const page = document.querySelector("#content .page");
  return { route: window.noir.app.route(), tabs: all("#sidebar .nav-item"), lit: all("#sidebar .nav-item.on"), foot: all("#sidebar .side-line"),
    page: page ? page.className : "", back: one("#content .back"), words: all("#content .tabs .tab"), open: all("#content .tabs .tab.on"),
    say: one(".h-say"), week: one(".h-week"), first: one(".panel.first"), rows: document.querySelectorAll(".panel.due .due-row").length,
    news: all(".home-news .news-row"), stand: all(".home-stand .stand-row"), fine: all(".home-stand .side-fine"),
    courses: all(".cw-course-row"), cwRows: all(".cw-row").length, title: one(".cw-top h2"), crumb: one(".cw-crumb"), cwTabs: all(".cw-tab"), cwOn: all(".cw-tab.on"), parts: all(".cw-part-name"),
    ask: one(".cw-ask .cw-head"), jobs: all(".job"), jobOn: all(".job.on"), steps: all(".job-open .node .node-label"), whose: [...document.querySelectorAll(".job-open .node .node-who")].map((node) => node.className.replace("node-who", "").trim() || (node.querySelector(".avatar") ? "face" : "")),
    sets: all(".set h2"), errors: window.__errors || [], wide: document.documentElement.scrollWidth > document.documentElement.clientWidth, size: [window.innerWidth, window.innerHeight],
    drawnSerif: document.fonts.check('40px "Instrument Serif"'), ground: getComputedStyle(document.body).backgroundColor };
})())"""


def seen(window, name):
    report["seen"][name] = got(window, SEEN)
    return report["seen"][name]


def go(window, where):
    js(window, f"window.noir.app.go({q(where)})")
    time.sleep(0.9)


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Kept only when it is in the page's own colours."""
    user, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    for call, takes, gives in ((user.GetWindowDC, [wintypes.HWND], wintypes.HDC), (gdi.CreateCompatibleDC, [wintypes.HDC], wintypes.HDC),
                               (gdi.CreateCompatibleBitmap, [wintypes.HDC, ctypes.c_int, ctypes.c_int], wintypes.HBITMAP),
                               (gdi.SelectObject, [wintypes.HDC, wintypes.HGDIOBJ], wintypes.HGDIOBJ), (user.PrintWindow, [wintypes.HWND, wintypes.HDC, wintypes.UINT], wintypes.BOOL),
                               (gdi.GetDIBits, [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT], ctypes.c_int),
                               (gdi.DeleteObject, [wintypes.HGDIOBJ], wintypes.BOOL), (gdi.DeleteDC, [wintypes.HDC], wintypes.BOOL),
                               (user.ReleaseDC, [wintypes.HWND, wintypes.HDC], ctypes.c_int)):
        call.argtypes, call.restype = takes, gives
    handle = window.native.Handle.ToInt64()
    rect = wintypes.RECT()
    for _ in range(50):  # the window's size is waited for: taken too soon, a picture was only its title bar's buttons
        user.GetWindowRect(handle, ctypes.byref(rect))
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if width >= 600 and height >= 400:
            break
        time.sleep(0.2)
    screen = user.GetWindowDC(handle)
    memory = gdi.CreateCompatibleDC(screen)
    bitmap = gdi.CreateCompatibleBitmap(screen, width, height)
    gdi.SelectObject(memory, bitmap)
    drawn = user.PrintWindow(handle, memory, 2)  # 2: the whole window as it draws itself, whatever is in front of it
    header = BitmapHeader(ctypes.sizeof(BitmapHeader), width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
    pixels = ctypes.create_string_buffer(width * height * 4)
    gdi.GetDIBits(memory, bitmap, 0, height, pixels, ctypes.byref(header), 0)
    gdi.DeleteObject(bitmap), gdi.DeleteDC(memory), user.ReleaseDC(handle, screen)
    image = Image.frombuffer("RGB", (width, height), pixels, "raw", "BGRX", 0, 1)
    small = image.resize((160, 100), Image.NEAREST)
    dots = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
    own = sum(1 for dot in dots if dot in OWN) / len(dots)
    keep = bool(drawn) and own > 0.5
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "size": [width, height], "share in the page's own colours": round(own, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")
    return keep




def look(window):
    check("the page is ready", wait_for(window, "Boolean(window.noir && window.noir.store && window.noir.store.isReady())"))
    js(window, "window.__errors = []; window.addEventListener('error', (event) => window.__errors.push(String(event.message)));")
    wait_for(window, "Boolean(window.noir.connections.told())")
    time.sleep(0.6)
    opened = seen(window, "opened")
    check("it opens on Home, and the side list is five tabs with Workspace among them", opened["route"] == "home" and opened["tabs"] == TABS and opened["lit"] == ["Home"], {key: opened[key] for key in ("route", "tabs", "lit")})
    picture(window, "1-home-nothing-connected")

    # A made-up Canvas by its token (which tells a standing) and a made-up Gradescope checked for the user (which shows scores),
    # each by the call the page's own form makes; then a Space for each course, as the page's own sheet makes them.
    js(window, """window.__set = null; (async () => {
      const api = window.pywebview.api, noir = window.noir;
      let done = await api.connect("canvas", "token", { address: "canvas.school.test", token: "made-up" });
      const also = await api.connect("gradescope", "check", { agreed: true });
      noir.connections.heard((also && also.listing) || done.listing);
      await new Promise((ok) => setTimeout(ok, 700));
      noir.connections.heard(await api.connections());
      for (const course of noir.courses.missing()) noir.courses.make(course, "");
      window.__set = { canvas: Boolean(done && done.ok), gradescope: Boolean(also && also.ok), spaces: noir.store.all("spaces").map((one) => one.name) };
    })(); true""")
    wait_for(window, "Boolean(window.__set)")
    time.sleep(1.0)
    report["set up"] = got(window, "JSON.stringify(window.__set)")
    home = seen(window, "home")
    check("Home says the week under its headline, lists what is due, and has where the user stands at its side",
          "This week:" in home["say"] and bool(home["week"]) and home["rows"] > 0 and any("%" in row for row in home["stand"]), {key: home[key] for key in ("say", "week", "rows", "news", "stand", "fine")})
    picture(window, "2-home")

    go(window, "coursework")
    first = seen(window, "assignments")
    check("the Assignments page lists each course with the user's grade in it, and one thing open with its tabs and its questions beside",
          len(first["courses"]) >= 3 and any("%" in row for row in first["courses"]) and first["cwRows"] > 3 and bool(first["title"]) and bool(first["cwTabs"]) and first["ask"].lower().startswith("your questions")
          and not first["errors"], {key: first[key] for key in ("courses", "cwRows", "title", "crumb", "cwTabs", "cwOn", "ask", "errors")})
    picture(window, "3-assignments-what-it-asks")

    # A draft of one made-up assignment: its instructions added, the Writer set to the practice run's made-up plan, and the
    # press's own call. This play's bridge answers the start with the real engine's events for a draft (a stand-in for the plan).
    js(window, f"""window.__draft = null; (async () => {{
      const noir = window.noir, store = noir.store;
      const item = noir.coursework.things(noir.connections.told()).find((one) => one.title === "Problem set 9");
      const space = store.spaceFor(noir.connections.courseOf(item), item.course);
      const writer = noir.starter.agentOf("writer");
      store.updateAgent(writer.id, {q(PLAN)});
      store.createResource({{ space: space.id, name: "Problem set 9 \u00b7 instructions", kind: "note", where: {q(ASKS)}, about: item }});
      noir.coursework.open(item.id);
      const done = await store.draft(space.id, item, {{ since: "" }});
      window.__draft = {{ ok: Boolean(done && done.ok), why: (done && done.why) || "" }};
    }})(); true""")
    wait_for(window, "Boolean(window.__draft)")
    report["draft"] = got(window, "JSON.stringify(window.__draft)")
    time.sleep(0.8)
    go(window, "operations")
    during = seen(window, "workflow, while it is written")
    check("Workflow lists the job and has it open, its steps as rows: code's steps marked as code, the Writer's with its face",
          bool(report["draft"] and report["draft"]["ok"]) and len(during["jobs"]) >= 1 and len(during["jobOn"]) == 1 and len(during["steps"]) >= 4 and "code" in during["whose"] and "face" in during["whose"]
          and not during["errors"], {key: during[key] for key in ("jobs", "jobOn", "steps", "whose", "errors")})
    picture(window, "4-workflow-while-it-is-written")
    bridge.rest.set()
    wait_for(window, "window.noir.store.all('artifacts').length > 0")
    time.sleep(0.8)
    after = seen(window, "workflow, the draft ready")
    check("when the draft is written the job waits for the user, who is a step of their own", "you" in after["whose"] and not after["errors"], {key: after[key] for key in ("jobs", "steps", "whose", "errors")})
    picture(window, "5-workflow-the-draft-ready")
    go(window, "coursework")
    drafted_ = seen(window, "assignments, the draft")
    check("the open assignment is on its draft's tab, part by part", drafted_["cwOn"] == ["The draft"] and len(drafted_["parts"]) == 3 and not drafted_["errors"], {key: drafted_[key] for key in ("title", "cwOn", "parts", "errors")})
    picture(window, "6-assignments-the-draft")
    go(window, "home")
    seen(window, "home, with a draft ready")
    picture(window, "7-home-with-a-draft-ready")

    # Settings and its own pages: words across the top, the open one lit, no way back needed.
    words = {}
    for at, (route, word) in enumerate(zip(("settings", "agents", "skills", "activity", "connections"), WORDS), start=8):
        go(window, route)
        now = seen(window, route)
        words[route] = now["lit"] == ["Settings"] and now["words"] == WORDS and now["open"] == [word] and now["back"] == "" and not now["errors"]
        picture(window, f"{at}-{word.lower()}")
    check("Settings' own pages are words across its top, Settings first, and each opens under the Settings tab", all(words.values()), words)
    settings = report["seen"]["settings"]
    check("Settings says the school, what does the work and what is kept", settings["sets"] == ["Your school", "The AI that does the work", "Kept on this computer"], settings["sets"])
    go(window, "spaces")
    space = seen(window, "workspace")
    check("Workspace is a tab of the side list, with the Spaces in it", space["lit"] == ["Workspace"] and space["back"] == "" and not space["errors"], {key: space[key] for key in ("lit", "back", "errors")})
    picture(window, "13-workspace")

    # Smaller windows: nothing runs off the side.
    sizes = {}
    for name, (width, height) in (("1100 by 760", (1100, 760)), ("the smallest it can be", workspace.SMALLEST)):
        window.resize(width, height)
        time.sleep(1.0)
        for route in ("home", "coursework", "operations", "settings"):
            go(window, route)
            now = seen(window, f"{route} at {name}")
            sizes[f"{route} at {name}"] = not now["wide"] and bool(now["tabs"]) and not now["errors"]
            picture(window, f"14-{route}-{width}x{height}")
    check("in a smaller window nothing runs off the side", all(sizes.values()), sizes)
    check("no error on the page, and nothing was opened in a browser", not got(window, "JSON.stringify(window.__errors)") and links == [], {"links": links})


class Played(workspace.Bridge):
    """A practice run's bridge, but for two things: a link is written down, not opened; and a task can be started, which is
    answered with the real engine's own events for a draft (a stand-in for the plan), first up to where the Writer writes,
    and the rest when the play says so."""

    rest = threading.Event()

    def open_link(self, link):
        links.append(link)
        return True

    def runtime(self):
        return {"connected": True, "why": "", "model": "a made-up model (this play asks no model anything)"}

    def start(self, brief):
        def tell():
            cut = next(at for at, event in enumerate(EVENTS) if event.get("type") == "Step" and event.get("stage") == "draft") + 1
            for event in EVENTS[:cut]:
                self._tell({**event, "run": brief["run"]})
                time.sleep(0.05)
            self.rest.wait(60)
            for event in EVENTS[cut:]:
                self._tell({**event, "run": brief["run"]})
                time.sleep(0.05)
        threading.Thread(target=tell, daemon=True).start()
        return {"ok": True, "way": "text"}


bridge = Played(SavedWorkspace(None))  # a practice run, as --practice makes it: its Connections and its plans are a practice's own


def play(window):
    try:
        look(window)
        report["ran to its end"] = True
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        bridge.rest.set()
        window.destroy()


x, y, width, height = workspace.open_size(workspace._work_area())
window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                               min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
bridge._window = window
window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)
window.events.closed += closed.set
webview.start(play, window)

whole = bool(report.get("ran to its end")) and all(one["holds"] for one in report["checks"].values()) and all(one["kept"] for one in report["pictures"].values())
report["every check holds"] = whole
if whole:
    for old in HERE.glob("*.png"):
        old.unlink()
    for file in sorted(MADE.glob("*.png")):
        shutil.copyfile(file, HERE / file.name)
    (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"checks": report["checks"], "pictures": {name: one["kept"] for name, one in report["pictures"].items()}, "set up": report.get("set up"), "draft": report.get("draft"), "error": report.get("error"), "trace": report.get("trace")}, indent=1, ensure_ascii=False)[:9000])
print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {MADE}")
shutil.rmtree(HOME, ignore_errors=True)
sys.exit(0 if whole else 1)
