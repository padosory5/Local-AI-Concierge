"""The course reader in the real window (23 December 2026): an assignment's questions as its site shows them, each with
the box Noir's answer goes in, and a course whole.

The user asked for an assignment's questions shown in Noir as on the website ("1. Question 1", then a text box with
Noir's answer), and for Noir to hold everything of a course once it can read the site: course work, questions, syllabus.
This play opens a practice window and photographs it.

A practice window, put together the way `python -m concierge.ui.workspace --practice` puts it together: the real page,
the real bridge, and a practice Connections whose Canvas is read "Through your browser" from a made-up reading, so
nothing is fetched, no browser is touched, nothing is kept and the computer's password store is never opened. The data
folder is a temporary one.

No model and no plan is asked anything. So that answers can be seen in their boxes, this play's bridge says tasks can be
started and answers a start with the events the real engine tells for a draft whose plan is a stand-in (the one
tests/test_drafting.py uses), written from the made-up assignment's own instructions as the reader hands them over.

The window is asked for its own picture at each screen (PrintWindow, never a piece of the screen). A picture is kept only
when it is in the page's own colours. Links are written down, not opened.

    python evals/school/course-reader/real_window.py     # writes real_window.json and its pictures here, only if every check holds
"""
import ctypes
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
HOME = Path(tempfile.mkdtemp(prefix="noir-reader-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-reader-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace  # noqa: E402
from concierge.connections import canvas_whole  # noqa: E402
from tests.test_drafting import asked, drafted, part  # noqa: E402
from tests.test_task_material import note  # noqa: E402

OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
PLAN = {"model": "codex:practice-model", "on": {"name": "A made-up model", "plan": "your ChatGPT plan", "company": "OpenAI"}}
report = {"pictures": {}, "checks": {}, "seen": {}}
q = json.dumps
closed = threading.Event()
links = []

# One made-up draft, told by the real engine with a stand-in for the plan: the made-up problem set's four questions, each
# answered under its own number. The instructions are the practice reading's own, as Noir hands them to a task.
NOW = datetime.now(timezone.utc)
HANDED, GOT = canvas_whole.practice(NOW)
ASKED = canvas_whole.instructions(HANDED, "2/assignments/2", GOT)["text"]
PARTS = [part("Question 1", "f'(x) = 3x² sin x + x³ cos x, by the product rule: the derivative of x³ times sin x, plus x³ times the derivative of sin x.", "the question itself"),
         part("Question 2", "(500 − 140) / 12 = 30 hours.", "the question's own figures"),
         part("Question 3", "A composite function is one function inside another, so a small change in x first changes the inner function and that change then moves the outer one. "
                            "The chain rule multiplies the two rates.\n\n(a) For sin(x²), the derivative is cos(x²) · 2x.\n\n(b) Without it one would write cos(x²), which leaves out how fast x² itself changes.",
              "the question itself"),
         part("Question 4", "About 19.6 m/s: (44.1 − 4.9) / (3 − 1) = 19.6, the average rate either side of t = 2.", "the table in the question", "", True,
              "The table has only three points, so this is an estimate of the rate at t = 2.")]
_, _, EVENTS = drafted(asked([note("Problem set 9 instructions", ASKED)], draft={"questions": ["1", "2", "3", "4"]}), parts=PARTS, note_="")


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
  return { route: window.noir.app.route(), lit: all("#sidebar .nav-item.on"),
    say: one(".h-say"), week: one(".h-week"), rows: document.querySelectorAll(".panel.due .due-row").length, stand: all(".home-stand .stand-row"), news: all(".home-news .news-row"),
    card: all(".conn .panel-head"), cardFacts: all(".conn .fact"), steps: all(".conn-steps li"),
    courses: all(".cw-course-row"), cwRows: all(".cw-row").length, title: one(".cw-top h2"), stood: one(".cw-stand"), cwTabs: all(".cw-tab"), cwOn: all(".cw-tab.on"),
    questions: all(".cw-qa .cw-q"), boxes: all(".cw-qa > .cw-part"), names: all(".cw-qa .cw-part-name"), loose: all(".cw-sheet > .cw-part").length,
    site: one(".cw-main .site"), facts: one(".site-facts"), tables: document.querySelectorAll(".site-table").length, formulas: all(".site-math"), subs: document.querySelectorAll(".cw-main sup, .cw-main sub").length,
    files: all(".cw-main .cw-file"), cant: all(".site-cant"), read: one(".site-read"),
    sheetHeads: all(".cw-course-page .cw-head"), work: all(".cw-work"), sheetTitle: one(".cw-course-page h2"), grade: one(".cw-course-page .cw-scored"),
    errors: window.__errors || [], wide: document.documentElement.scrollWidth > document.documentElement.clientWidth, size: [window.innerWidth, window.innerHeight] };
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





def press(window, words, within="#content"):
    """Press the first button that says exactly these words, as a click on it."""
    return js(window, f"""(() => {{ const node = [...document.querySelectorAll({q(within)} + " button")].find((one) => one.innerText.trim() === {q(words)} && !one.disabled);
      if (node) node.click(); return Boolean(node); }})()""")


def open_thing(window, title):
    js(window, f"""(() => {{ const noir = window.noir; const item = noir.coursework.things(noir.connections.told()).find((one) => one.title === {q(title)});
      noir.coursework.open(item.id); noir.app.go("coursework"); noir.app.render(); }})()""")
    time.sleep(0.5)


def look(window):
    check("the page is ready", wait_for(window, "Boolean(window.noir && window.noir.store && window.noir.store.isReady())"))
    js(window, "window.__errors = []; window.addEventListener('error', (event) => window.__errors.push(String(event.message))); window.addEventListener('unhandledrejection', (event) => window.__errors.push(String(event.reason)));")
    wait_for(window, "Boolean(window.noir.connections.told())")
    time.sleep(0.6)

    # Canvas, read through the browser: the call the page's own sheet makes once its box is ticked. In a practice run the helper
    # is made up and there at once, with a made-up reading. Then a Space for each course, as the page's own sheet makes them.
    js(window, """window.__set = null; (async () => {
      const api = window.pywebview.api, noir = window.noir;
      const refused = await api.connect("canvas", "browser", {});
      const done = await api.connect("canvas", "browser", { agreed: true });
      noir.connections.heard(done.listing);
      for (const course of noir.courses.missing()) noir.courses.make(course, "");
      window.__set = { refused: (refused && refused.why) || "", ok: Boolean(done && done.ok), spaces: noir.store.all("spaces").map((one) => one.name) };
    })(); true""")
    wait_for(window, "Boolean(window.__set)")
    time.sleep(0.8)
    report["set up"] = got(window, "JSON.stringify(window.__set)")
    check("nothing is set up until the box is ticked, and then Canvas is read through the browser", "Tick the box" in report["set up"]["refused"] and report["set up"]["ok"], report["set up"])

    go(window, "connections")
    card = seen(window, "connections")
    check("the card says it is read through the browser, with the helper there and its site read",
          any("Reading through your browser" in head for head in card["card"]) and any("Through your browser" in fact for fact in card["cardFacts"]) and not card["errors"],
          {key: card[key] for key in ("card", "cardFacts", "steps", "errors")})
    picture(window, "1-connections-read-through-the-browser")

    go(window, "home")
    home = seen(window, "home")
    check("Home lists the work and says where the user stands in each course", home["rows"] >= 5 and sum("%" in row for row in home["stand"]) == 3 and not home["errors"],  # three courses' standings; the rows after them are the latest scores
          {key: home[key] for key in ("say", "week", "rows", "stand", "news", "errors")})
    picture(window, "2-home")

    # One assignment whose page numbers its questions: the second tab is its questions, each with an empty box.
    open_thing(window, "Problem set 9")
    wait_for(window, "document.querySelectorAll('.cw-qa').length >= 4")
    before = seen(window, "questions, before Noir answers")
    check("an assignment opens on its questions, each as the site shows it with the box Noir's answer goes in",
          before["cwOn"] == ["Questions"] and len(before["questions"]) == 4 and before["questions"][0].startswith("1.") and len(before["boxes"]) == 4
          and all("hasn't answered" in box for box in before["boxes"]) and before["tables"] == 1 and len(before["formulas"]) == 1 and before["subs"] >= 2 and not before["errors"],
          {key: before[key] for key in ("title", "cwTabs", "cwOn", "questions", "boxes", "tables", "formulas", "subs", "errors")})
    picture(window, "3-questions-each-with-its-box")

    press(window, "What it asks")
    time.sleep(0.5)
    asks_ = seen(window, "what it asks")
    check("what it asks is shown as the site shows it: its numbers, its table and formula, what it is worth and how it is handed in",
          asks_["cwOn"] == ["What it asks"] and "1." in asks_["site"] and "20 points" in asks_["facts"] and "of the grade" in asks_["facts"] and "Canvas" in asks_["read"] and not asks_["errors"],
          {key: asks_[key] for key in ("cwOn", "facts", "site", "read", "errors")})
    picture(window, "4-what-it-asks-as-the-site-shows-it")

    # One whose questions are in a file its instructions link to: read from the file the helper fetched.
    open_thing(window, "Lab report 3")
    wait_for(window, "document.querySelectorAll('.cw-qa').length >= 4")
    lab = seen(window, "questions from a linked file")
    press(window, "What it asks")
    time.sleep(0.5)
    lab_asks = seen(window, "a linked file, what it asks")
    check("where the questions are in a file the instructions link to, they are read from that file, and the file says how it stands",
          len(lab["questions"]) == 4 and "hypothesis" in lab["questions"][0] and any("Lab 3 handout.pdf" in row and "read" in row for row in lab_asks["files"]) and not lab_asks["errors"],
          {"questions": lab["questions"], "files": lab_asks["files"], "site": lab_asks["site"], "errors": lab_asks["errors"]})
    picture(window, "5-questions-from-a-linked-file")

    # A quiz: Noir says it can't read its questions, and offers no draft.
    open_thing(window, "Quiz 6")
    time.sleep(0.8)
    quiz = seen(window, "a quiz")
    check("a quiz has no draft, and says its questions can't be read", quiz["cwTabs"] == ["What it covers"] and any("quiz" in line.lower() for line in quiz["cant"]) and not quiz["errors"],
          {key: quiz[key] for key in ("cwTabs", "cant", "errors")})

    # Noir's answers: the Writer set to the practice run's made-up plan, "Answer them" pressed, and its question answered yes.
    # This play's bridge answers the start with the real engine's events for a draft (a stand-in for the plan).
    js(window, f"window.noir.store.updateAgent(window.noir.starter.agentOf('writer').id, {q(PLAN)}); true")
    open_thing(window, "Problem set 9")
    press(window, "Questions")  # the tab pressed last for a thing stays open for it, and "What it asks" was
    wait_for(window, "document.querySelectorAll('.cw-qa').length >= 4")
    pressed = press(window, "Answer them")
    wait_for(window, "Boolean(document.querySelector('#layer .dialog'))", 5)
    report["asked before the press"] = got(window, "JSON.stringify((document.querySelector('#layer .dialog') || { innerText: '' }).innerText)")
    yes = press(window, "Draft it", "#layer")
    wait_for(window, "window.noir.store.all('artifacts').length > 0", 30)
    time.sleep(1.0)
    answered = seen(window, "each question with Noir's answer")
    check("pressed, each question has Noir's answer in the box under it, with what it rests on and where it was unsure",
          bool(pressed) and bool(yes) and "instructions as Canvas shows them" in report["asked before the press"] and answered["cwOn"] == ["Questions"] and len(answered["questions"]) == 4
          and len(answered["boxes"]) == 4 and "30 hours" in answered["boxes"][1] and "unsure" in answered["boxes"][3].lower() and answered["loose"] == 0
          and [name.lower() for name in answered["names"]] == ["noir's answer"] * 4 and not answered["errors"],
          {"asked before the press": report["asked before the press"], **{key: answered[key] for key in ("cwOn", "questions", "boxes", "names", "loose", "errors")}})
    picture(window, "6-each-question-with-noirs-answer")
    report["sent to the writer"] = [event for event in bridge.briefs]

    # A course whole.
    js(window, """(() => { const node = [...document.querySelectorAll(".cw-about")][0]; if (node) node.click(); return Boolean(node); })()""")
    wait_for(window, "Boolean(document.querySelector('.cw-course-page .site'))")
    time.sleep(0.5)
    course = seen(window, "a course whole")
    check("About this course shows what Noir read of it: its syllabus as the site shows it, how the grade is made up, all its work, its materials",
          bool(course["sheetTitle"]) and "%" in course["grade"] and [head.lower() for head in course["sheetHeads"]][:4] == ["syllabus", "how the grade is made up", "all its work", "materials"]
          and len(course["work"]) >= 3 and not course["errors"], {key: course[key] for key in ("sheetTitle", "grade", "sheetHeads", "work", "errors")})
    picture(window, "7-a-course-whole")

    # A smaller window: nothing runs off the side.
    sizes = {}
    for name, (width, height) in (("1100 by 760", (1100, 760)), ("the smallest it can be", workspace.SMALLEST)):
        window.resize(width, height)
        time.sleep(1.0)
        open_thing(window, "Problem set 9")
        press(window, "Questions")
        wait_for(window, "document.querySelectorAll('.cw-qa').length >= 4")
        now = seen(window, f"questions at {name}")
        sizes[name] = not now["wide"] and len(now["questions"]) == 4 and not now["errors"]
        report["seen"][f"sizes {name}"] = {key: now[key] for key in ("wide", "size", "cwOn", "errors")} | {"questions": len(now["questions"])}
        picture(window, f"8-questions-{width}x{height}")
    check("in a smaller window nothing runs off the side", all(sizes.values()), sizes)
    check("no error on the page, and nothing was opened in a browser", not got(window, "JSON.stringify(window.__errors)") and links == [], {"links": links, "errors": got(window, "JSON.stringify(window.__errors)")})


class Played(workspace.Bridge):
    """A practice run's bridge, but for two things: a link is written down, not opened; and a task can be started, which is
    answered with the real engine's own events for a draft (a stand-in for the plan)."""

    briefs: list = []

    def open_link(self, link):
        links.append(link)
        return True

    def runtime(self):
        return {"connected": True, "why": "", "model": "a made-up model (this play asks no model anything)"}

    def start(self, brief):
        self.briefs.append({"task": brief.get("task"), "draft": brief.get("draft"), "resources": [{"name": one.get("name"), "kind": one.get("kind"), "allowed": one.get("allowed")} for one in brief.get("resources", [])]})

        def tell():
            for event in EVENTS:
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
print(json.dumps({"fails": {name: one for name, one in report["checks"].items() if not one["holds"]}, "sizes": {name: one for name, one in report["seen"].items() if name.startswith("sizes")}}, indent=1, ensure_ascii=False)[:6000])
print(json.dumps({"checks": {name: one["holds"] for name, one in report["checks"].items()}, "pictures": {name: one["kept"] for name, one in report["pictures"].items()}, "set up": report.get("set up"), "error": report.get("error"), "trace": report.get("trace")}, indent=1, ensure_ascii=False)[:9000])
print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {MADE}")
shutil.rmtree(HOME, ignore_errors=True)
sys.exit(0 if whole else 1)
