"""A course's grade with every place's scores in it, in the real window (24 December 2026).

The user, on their own school work: a course showed 99%, "which isn't true because it didn't calculated my exam grades
with it". Its exams were marked at another place, and the course site's own total was of its homework alone. This play
opens a practice window and photographs what was built for it: Home's line for a grade Noir worked out, the course's
page with the grade part by part, a score moved to another part, and the shares set by hand.

A practice window, put together the way `python -m concierge.ui.workspace --practice` puts it together: the real page, the
real bridge, and a practice Connections whose made-up Canvas is read whole and whose made-up Gradescope is checked, each
connected by the call the page's own sheet makes. One made-up course's midterm is marked at the made-up Gradescope only.
Nothing is fetched, no browser is touched, nothing is kept and the computer's password store is never opened. The data
folder is a temporary one. No model and no plan is asked anything, and nothing here is anybody's real course.

The window is asked for its own picture at each screen (PrintWindow, never a piece of the screen). A picture is kept only
when it is in the page's own colours. Links are written down, not opened.

    python evals/school/grades/real_window.py     # writes real_window.json and its pictures here, only if every check holds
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
HOME = Path(tempfile.mkdtemp(prefix="noir-grades-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-grades-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace  # noqa: E402
from concierge.connections import terms  # noqa: E402

OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
report = {"pictures": {}, "checks": {}, "seen": {}}
q = json.dumps
closed = threading.Event()
links = []

# One made-up draft, told by the real engine with a stand-in for the plan: the made-up problem set's four questions, each
# answered under its own number. The instructions are the practice reading's own, as Noir hands them to a task.
NOW = datetime.now(timezone.utc)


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
  const all = (pick) => [...document.querySelectorAll(pick)].map((one) => one.innerText.trim().replace(/\\s+/g, " "));
  const one = (pick) => (document.querySelector(pick) || { innerText: "" }).innerText.trim().replace(/\\s+/g, " ");
  return { route: window.noir.app.route(), stand: all(".home-stand .stand-row"), standFine: all(".home-stand .side-fine"), goes: [...document.querySelectorAll(".home-stand button.stand-row.go")].length,
    courses: all(".cw-course-row"), by: all(".cw-grade-by"),
    title: one(".cw-course-page h2"), grade: one(".cw-course-page .cw-scored"), top: all(".cw-course-page .cw-top .part-quiet"), heads: all(".cw-course-page .cw-head"), parts: all(".cw-gpart-head"),
    rows: all(".cw-score-row"), moves: [...document.querySelectorAll(".cw-score-row select")].map((node) => [...node.options].map((option) => option.textContent)), quiet: all(".cw-course-page .cw-main .part-quiet"),
    uses: all(".cw-course-page .cw-file"), handed: one(".cw-handed"), acts: all(".cw-course-page .cw-main .cw-acts button"),
    dialog: one("#layer .dialog h2"), boxes: [...document.querySelectorAll("#layer .dialog input")].map((node) => node.value), total: one("#layer .cw-share-total"), dialogButtons: all("#layer .dialog-foot button"),
    dialogFits: (() => { const pane = document.querySelector("#layer .dialog"); if (!pane) return null; const box = pane.getBoundingClientRect(); return box.top >= 0 && box.bottom <= window.innerHeight; })(),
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


def picture(window, name, under_a_sheet=False):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Kept only when it is in the page's own colours.
    Under a sheet the page is dimmed, so its own colours are darker ones: there the picture is kept when it is that dark all over."""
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
    own = sum(1 for dot in dots if (max(dot) <= 36 and max(dot) - min(dot) <= 8 if under_a_sheet else dot in OWN)) / len(dots)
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



def pick(window, words):
    """Press a filter, or a line of the open menu, that says these words."""
    return js(window, f"""(() => {{ const node = [...document.querySelectorAll(".cw-filters button, .menu .menu-item")].find((one) => one.innerText.trim().replace(/\\s+/g, " ").toLowerCase().startsWith({q(words)}.toLowerCase()));  // the stylesheet draws a filter in capitals
      if (node) node.click(); return Boolean(node); }})()""")


def look(window):
    check("the page is ready", wait_for(window, "Boolean(window.noir && window.noir.store && window.noir.store.isReady())"))
    js(window, "window.__errors = []; window.addEventListener('error', (event) => window.__errors.push(String(event.message))); window.addEventListener('unhandledrejection', (event) => window.__errors.push(String(event.reason)));")
    wait_for(window, "Boolean(window.noir.connections.told())")
    time.sleep(0.6)
    # Both places, each by the call the page's own sheet makes once its box is ticked, then a Space for each course of this term.
    js(window, """window.__set = null; (async () => {
      const api = window.pywebview.api, noir = window.noir;
      await api.connect("canvas", "browser", { agreed: true });
      const done = await api.connect("gradescope", "check", { agreed: true });
      noir.connections.heard(done.listing);
      for (const course of noir.courses.missing()) noir.courses.make(course, "");
      window.__set = { ok: Boolean(done && done.ok) };
    })(); true""")
    wait_for(window, "Boolean(window.__set)")
    time.sleep(0.8)
    check("both places connect", got(window, "JSON.stringify(window.__set)")["ok"])

    # 1. Home: the course whose midterm is marked at the other place says Noir's estimate, and its line can be pressed.
    go(window, "home")
    home = seen(window, "home")
    bio = next((row for row in home["stand"] if row.startswith("BIO 201")), "")
    check("Home says the grade Noir worked out as Noir's estimate, and a course's own total as it was",
          "estimate" in bio.lower() and "87.2%" in bio and home["goes"] == 1 and any(row.startswith("ENGL 110") and "88.0%" in row and "B+" in row for row in home["stand"])
          and any("Noir" in line and "estimate" in line for line in home["standFine"]) and not home["errors"], {key: home[key] for key in ("stand", "standFine", "goes", "errors")})
    picture(window, "1-home-noirs-estimate")

    # 2. Its line opens the course's own page: the grade part by part, the other place's score under its part, what the course uses.
    js(window, 'document.querySelector(".home-stand button.stand-row.go").click(); true')
    wait_for(window, 'Boolean(document.querySelector(".cw-course-page .cw-gpart-head"))')
    time.sleep(0.5)
    course = seen(window, "course")
    check("the course's page shows the grade part by part, with the score the other place holds under its part",
          course["route"] == "coursework" and "87.2%" in course["grade"] and "estimate" in course["grade"].lower() and len(course["parts"]) == 3 and any(row.startswith("Exams") and "85.5%" in row and "Gradescope" in row for row in course["parts"])
          and len(course["rows"]) == 1 and "Midterm 1" in course["rows"][0] and "41.5 / 50" in course["rows"][0] and course["moves"] == [["Move it to another part", "Labs", "Quizzes", "Exams"]]
          and any("Canvas shows 91.4% A-" in line for line in course["top"]) and course["heads"][:3] == ["HOW THE GRADE IS MADE UP", "WHAT THIS COURSE USES", "SYLLABUS"] and not course["wide"],
          {key: course[key] for key in ("grade", "top", "heads", "parts", "rows", "moves", "quiet")})
    check("it says what the course uses and where its work is handed in",
          any(row.startswith("Gradescope") and "connected" in row for row in course["uses"]) and any("Panopto" in row and "not connected" in row for row in course["uses"]) and "handed in" in course["handed"], {"uses": course["uses"], "handed": course["handed"]})
    picture(window, "2-the-grade-part-by-part")

    # 3. The midterm moved to another part: the page and Home's line follow, and its name can decide again.
    js(window, '(() => { const pick = document.querySelector(".cw-score-row select"); pick.value = "Quizzes"; pick.dispatchEvent(new Event("change")); })(); true')
    wait_for(window, '[...document.querySelectorAll(".cw-gpart-head")].some((one) => one.innerText.includes("83.0%"))')
    time.sleep(0.4)
    moved = seen(window, "moved")
    check("a score moved to another part is counted there, and can go by its name again",
          any(row.startswith("Quizzes") and "83.0%" in row for row in moved["parts"]) and "87.6%" in moved["grade"] and "By its name again" in moved["rows"][0], {key: moved[key] for key in ("grade", "parts", "rows")})
    picture(window, "3-a-score-moved-to-another-part")
    press(window, "By its name again", ".cw-course-page")
    wait_for(window, '[...document.querySelectorAll(".cw-gpart-head")].some((one) => one.innerText.includes("85.5%"))')

    # 4. Set the shares: the parts in use to start from, a total that says when they don't come to a hundred.
    press(window, "Set the shares", ".cw-course-page")
    wait_for(window, 'Boolean(document.querySelector("#layer .dialog"))')
    time.sleep(0.6)  # the sheet fades in
    sheet = seen(window, "sheet")
    check("the sheet starts from the parts in use, says what they come to, and fits the window",
          sheet["dialog"].startswith("How BIO 201") and sheet["boxes"] == ["Labs", "30", "Quizzes", "20", "Exams", "50"] and "100%" in sheet["total"] and sheet["dialogFits"] and sheet["dialogButtons"] == ["Cancel", "Save"],
          {key: sheet[key] for key in ("dialog", "boxes", "total", "dialogFits", "dialogButtons")})
    picture(window, "4-set-the-shares", under_a_sheet=True)
    js(window, """(() => { const boxes = [...document.querySelectorAll("#layer .dialog input")]; const type = (node, value) => { node.value = value; node.dispatchEvent(new Event("input")); };
      type(boxes[1], "40"); type(boxes[3], "0"); type(boxes[5], "70"); })(); true""")
    time.sleep(0.3)
    off = seen(window, "sheet off")
    check("shares that don't come to a hundred are said as they are typed", "110%" in off["total"] and "must come to 100" in off["total"], off["total"])
    js(window, """(() => { const boxes = [...document.querySelectorAll("#layer .dialog input")]; const type = (node, value) => { node.value = value; node.dispatchEvent(new Event("input")); };
      type(boxes[2], ""); type(boxes[3], ""); type(boxes[5], "60"); })(); true""")
    press(window, "Save", "#layer .dialog")
    wait_for(window, '!document.querySelector("#layer .dialog") && [...document.querySelectorAll(".cw-course-page .part-quiet")].some((one) => one.innerText.includes("your own shares"))')
    time.sleep(0.4)
    shared = seen(window, "shared")
    check("with their own shares the grade is worked out by them, and said so",
          len(shared["parts"]) == 2 and shared["parts"][0].startswith("Labs") and "40%" in shared["parts"][0] and "87.3%" in shared["grade"] and "Change the shares" in shared["acts"] and any("your own shares" in line for line in shared["top"]),
          {key: shared[key] for key in ("grade", "top", "parts", "acts")})
    picture(window, "5-by-your-own-shares")
    go(window, "home")
    check("Home's line follows", any(row.startswith("BIO 201") and "87.3%" in row for row in seen(window, "home shared")["stand"]), report["seen"]["home shared"]["stand"])
    js(window, 'document.querySelector(".home-stand button.stand-row.go").click(); true')
    wait_for(window, 'Boolean(document.querySelector(".cw-course-page .cw-gpart-head"))')
    press(window, "Change the shares", ".cw-course-page")
    wait_for(window, 'Boolean(document.querySelector("#layer .dialog"))')
    press(window, "Use the course's own again", "#layer .dialog")
    wait_for(window, '!document.querySelector("#layer .dialog") && [...document.querySelectorAll(".cw-gpart-head")].length === 3')
    time.sleep(0.4)
    back = seen(window, "back")
    check("their word taken back, the course's own parts decide again", "87.2%" in back["grade"] and len(back["parts"]) == 3 and "Set the shares" in back["acts"], {key: back[key] for key in ("grade", "parts", "acts")})

    # 5. The Assignments list says whose each course's grade is.
    listed = seen(window, "list")
    check("the Assignments list says whose each grade is", any(row.startswith("BIO 201") and "87.2%" in row for row in listed["courses"]) and "NOIR\u2019S ESTIMATE" in [word.upper() for word in listed["by"]], {"courses": listed["courses"], "by": listed["by"]})

    # 6. Smaller windows: nothing runs off the side of the course's page.
    sizes = {}
    for width, height in ((1100, 760), (720, 640)):
        window.resize(width, height)
        time.sleep(0.9)
        at = seen(window, f"sizes {width}x{height}")
        sizes[f"{width}x{height}"] = not at["wide"] and len(at["parts"]) == 3
        picture(window, f"6-at-{width}-by-{height}")
    check("in a smaller window nothing runs off the side", all(sizes.values()), sizes)
    check("no error on the page, and nothing was opened in a browser", not got(window, "JSON.stringify(window.__errors)") and links == [], {"links": links, "errors": got(window, "JSON.stringify(window.__errors)")})


class Played(workspace.Bridge):
    """A practice run's bridge, but that a link is written down, not opened."""

    def open_link(self, link):
        links.append(link)
        return True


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
print(json.dumps({"fails": {name: one for name, one in report["checks"].items() if not one["holds"]}, "sizes": {name: one["size"] for name, one in report["seen"].items() if name.startswith("sizes")}}, indent=1, ensure_ascii=False)[:6000])
print(json.dumps({"checks": {name: one["holds"] for name, one in report["checks"].items()}, "pictures": {name: one["kept"] for name, one in report["pictures"].items()}, "set up": report.get("set up"), "error": report.get("error"), "trace": report.get("trace")}, indent=1, ensure_ascii=False)[:9000])
print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {MADE}")
shutil.rmtree(HOME, ignore_errors=True)
sys.exit(0 if whole else 1)
