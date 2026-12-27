"""The Assignments list folded to what is to do, a course to come under its own term, and the higher of a syllabus's two
ways to work a grade out, in the real window (25 December 2026).

The user: "Did Noir calculated the grades on the best scheme? ... Also the assignments on the side tab is too long make it
so that it can be folded. Also [a course] is for winter 2027 Idk why its in Autumn 2026 ... I want the assignments page to
be easier to read". This play opens a practice window and photographs what was built for it: the list as it first stands
(each course a line, only what is to do open), what is done opened and put away again, a course folded away, a filter, the
course that is of the term to come, the course whose syllabus lists two ways with the higher one used and said, and the
course whose gradebook the site keeps itself, where the other place's copy of a mark is not added.

A practice window, put together the way `python -m concierge.ui.workspace --practice` puts it together: the real page, the
real bridge, and a practice Connections whose made-up Canvas is read whole and whose made-up Gradescope is checked, each
connected by the call the page's own sheet makes. Nothing is fetched, no browser is touched, nothing is kept and the
computer's password store is never opened. The data folder is a temporary one. No model and no plan is asked anything, and
nothing here is anybody's real course.

The window is asked for its own picture at each screen (PrintWindow, never a piece of the screen). A picture is kept only
when it is in the page's own colours. Links are written down, not opened.

    python evals/school/readable/real_window.py     # writes real_window.json and its pictures here, only if every check holds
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
HOME = Path(tempfile.mkdtemp(prefix="noir-readable-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-readable-made-"))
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
  const text = (node) => (node ? node.textContent.trim().replace(/\\s+/g, " ") : "");
  const all = (pick) => [...document.querySelectorAll(pick)].map(text);
  const one = (pick) => text(document.querySelector(pick));
  const list = document.querySelector(".cw-list");
  const folds = []; let term = "";
  for (const node of list ? [...list.children] : []) {
    if (node.classList.contains("cw-term-head")) term = text(node);
    if (!node.classList.contains("cw-course-head")) continue;
    const body = node.nextElementSibling && node.nextElementSibling.classList.contains("cw-course-body") ? node.nextElementSibling : null;
    const fold = node.querySelector(".cw-course-fold");
    folds.push({ course: text(node.querySelector(".cw-course")), under: term, open: fold.getAttribute("aria-expanded") === "true", says: text(node.querySelector(".cw-course-says")), need: Boolean(node.querySelector(".cw-course-says.need")),
      grade: text(node.querySelector(".cw-grade")),
      groups: body ? [...body.querySelectorAll(".cw-group")].map((each) => `${text(each.querySelector(".cw-group-name"))} ${text(each.querySelector(".cw-group-n"))}${each.getAttribute("aria-expanded") === "true" ? " (open)" : ""}`) : [],
      rows: body ? [...body.querySelectorAll(".cw-row .cw-title")].map(text) : [] });
  }
  const rows = [...document.querySelectorAll(".cw-list .cw-row")];
  return { route: window.noir.app.route(), folds, rows: rows.length, tallest: Math.max(0, ...rows.map((row) => Math.round(row.getBoundingClientRect().height))), needs: rows.filter((row) => row.classList.contains("need")).map((row) => text(row.querySelector(".cw-title"))),
    listed: window.noir.coursework.things(window.noir.connections.told()).length, chips: all(".cw-filters .cw-chip"), term: one(".cw-term"), heads: all(".cw-term-head"),
    scrolls: list ? list.scrollHeight > list.clientHeight + 2 : null, open: one(".cw-detail .cw-top-what h2"),
    stand: all(".home-stand .stand-row"), goes: [...document.querySelectorAll(".home-stand button.stand-row.go")].map(text),
    title: one(".cw-course-page h2"), grade: one(".cw-course-page .cw-scored"), top: all(".cw-course-page .cw-top .part-quiet"), schemes: one(".cw-schemes"), parts: all(".cw-gpart-head"),
    scores: all(".cw-score-row"), dropped: all(".cw-score-row.dropped"), held: one(".cw-held"), quiet: all(".cw-course-page .cw-main .part-quiet"),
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


def fold(window, cls, starts):
    """Press a line that opens or shuts what is under it: a course's, or a group's, by the words it starts with."""
    return js(window, f"""(() => {{ const node = [...document.querySelectorAll(".cw-list " + {q(cls)})].find((one) => one.textContent.trim().replace(/\\s+/g, " ").startsWith({q(starts)}));
      if (node) node.click(); return Boolean(node); }})()""")


def about(window, course):
    """Press About on a course's own line of the list."""
    return js(window, f"""(() => {{ const head = [...document.querySelectorAll(".cw-course-head")].find((one) => one.querySelector(".cw-course").textContent.trim() === {q(course)});
      const node = head && head.querySelector(".cw-about"); if (node) node.click(); return Boolean(node); }})()""")


def look(window):
    check("the page is ready", wait_for(window, "Boolean(window.noir && window.noir.store && window.noir.store.isReady())"))
    js(window, "window.__errors = []; window.addEventListener('error', (event) => window.__errors.push(String(event.message))); window.addEventListener('unhandledrejection', (event) => window.__errors.push(String(event.reason)));")
    wait_for(window, "Boolean(window.noir.connections.told())")
    time.sleep(0.6)
    # Both places, each by the call the page's own sheet makes once its box is ticked, then a Space for each course.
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
    coming = terms.practice_next(NOW)

    # 1. The Assignments list as it first stands: each course a line, and under it only what is to do.
    wait_for(window, 'document.getElementById("toast").hidden', seconds=12)  # the practice run's grades are said in a toast as the window opens: the picture is of the page
    go(window, "coursework")
    wait_for(window, 'Boolean(document.querySelector(".cw-list .cw-course-head"))')
    time.sleep(0.5)
    first = seen(window, "first")
    by = {one["course"]: one for one in first["folds"]}
    check("each course is a line that says what waits, and only what is to do is open under it",
          [one["course"] for one in first["folds"]] == ["BIO 201", "ENGL 110", "MATH 240", "CHEM 238"] and all(one["open"] for one in first["folds"])
          and by["BIO 201"]["says"] == "1 overdue \u00b7 3 to do \u00b7 3 new grades" and by["BIO 201"]["need"] and by["BIO 201"]["groups"] == ["To do 3 (open)", "Done 4"]
          and by["MATH 240"]["groups"] == ["To do 2 (open)", "Done 4"] and by["ENGL 110"]["says"].startswith("1 to do \u00b7 next ") and not by["ENGL 110"]["need"],
          first["folds"])
    check("of sixteen things seven are seen, each on one line, and the list needs no scrolling",
          first["listed"] == 16 and first["rows"] == 7 and first["tallest"] <= 40 and first["scrolls"] is False and first["needs"] == ["Lab report 3"] and first["open"] == "Lab report 3" and not first["wide"],
          {key: first[key] for key in ("listed", "rows", "tallest", "scrolls", "needs", "open")})
    check("a course of the term to come stands after this term's, under that term's own name",
          by["CHEM 238"]["under"] == f"{coming}coming up" and all(by[name]["under"] == "" for name in ("BIO 201", "ENGL 110", "MATH 240")) and first["heads"] == [f"{coming}coming up"] and by["CHEM 238"]["grade"] == "",
          {"heads": first["heads"], "term": first["term"], "under": {name: one["under"] for name, one in by.items()}})
    check("each course's grade says whose number it is", "91.4%" in by["BIO 201"]["grade"] and "estimate" not in by["BIO 201"]["grade"].lower() and "92.7%" in by["MATH 240"]["grade"] and "estimate" in by["MATH 240"]["grade"].lower(),
          {name: one["grade"] for name, one in by.items()})
    picture(window, "1-the-list-as-it-first-stands")

    # 2. What is done, opened at a press and put away again.
    fold(window, ".cw-group", "Done")
    time.sleep(0.4)
    done = seen(window, "done opened")
    bio = next(one for one in done["folds"] if one["course"] == "BIO 201")
    check("what is done opens at a press, each with its score, and is put away again", bio["groups"] == ["To do 3 (open)", "Done 4 (open)"] and bio["rows"][3:] == ["Field notes", "Lab report 2", "Midterm bubble", "Midterm 1"] and done["rows"] == 11 and done["tallest"] <= 40,
          {"groups": bio["groups"], "rows": bio["rows"]})
    picture(window, "2-what-is-done-opened")
    fold(window, ".cw-group", "Done")
    time.sleep(0.3)
    check("put away again", seen(window, "done shut")["rows"] == 7, report["seen"]["done shut"]["rows"])

    # 3. A course folded away: its line still says what waits.
    fold(window, ".cw-course-fold", "BIO 201")
    time.sleep(0.4)
    shut = seen(window, "folded")
    bio = next(one for one in shut["folds"] if one["course"] == "BIO 201")
    check("a course folds away at a press, and its line still says what waits", bio["open"] is False and bio["rows"] == [] and bio["says"] == "1 overdue \u00b7 3 to do \u00b7 3 new grades" and bio["need"] and shut["rows"] == 4, bio)
    picture(window, "3-a-course-folded-away")
    go(window, "home")
    go(window, "coursework")
    time.sleep(0.3)
    check("it stays as it was left when the page is come back to", next(one for one in seen(window, "back again")["folds"] if one["course"] == "BIO 201")["open"] is False, report["seen"]["back again"]["folds"][0])
    fold(window, ".cw-course-fold", "BIO 201")
    time.sleep(0.3)

    # 4. A filter shows what it finds in every course, and a course's line stays about the course.
    pick(window, "Grades")
    time.sleep(0.4)
    grades = seen(window, "grades")
    by = {one["course"]: one for one in grades["folds"]}
    check("a filter shows what it finds without another press, and a course's line stays about the whole course",
          by["BIO 201"]["groups"] == ["Done 3 (open)"] and by["MATH 240"]["groups"] == ["Done 4 (open)"] and by["BIO 201"]["says"] == "1 overdue \u00b7 3 to do \u00b7 3 new grades" and by["ENGL 110"]["rows"] == [] and "CHEM 238" not in by,
          grades["folds"])
    picture(window, "4-the-grades-filter")
    pick(window, "All")
    time.sleep(0.3)

    # 5. A row pressed opens that thing at the right, and the list stays as it was.
    js(window, '[...document.querySelectorAll(".cw-list .cw-row")].find((row) => row.querySelector(".cw-title").textContent.trim() === "Problem set 9").click(); true')
    time.sleep(0.4)
    opened = seen(window, "opened")
    check("a row pressed opens that thing, and the list stays as it was", opened["open"] == "Problem set 9" and opened["rows"] == 7, {"open": opened["open"], "rows": opened["rows"]})

    # 6. Home says the grade by the higher of the syllabus's two ways as Noir's estimate, and its line opens the course.
    go(window, "home")
    home = seen(window, "home")
    check("Home says the grade Noir worked out as its estimate, and the site's own totals as they were",
          any(row.startswith("MATH 240") and "92.7%" in row and "estimate" in row.lower() for row in home["stand"]) and any(row.startswith("BIO 201") and "91.4%" in row and "estimate" not in row.lower() for row in home["stand"])
          and len(home["goes"]) == 1 and not any(row.startswith("CHEM 238") for row in home["stand"]), {"stand": home["stand"], "goes": home["goes"]})
    js(window, 'document.querySelector(".home-stand button.stand-row.go").click(); true')
    wait_for(window, 'Boolean(document.querySelector(".cw-course-page .cw-gpart-head"))')
    time.sleep(0.5)
    course = seen(window, "two ways")
    check("the course's page says the syllabus lists two ways, which one is the higher, and what the other gives",
          course["schemes"] == "Your syllabus lists 2 ways to work the grade out, and the higher one counts. So far that is Grading scheme 2: 92.7%. Grading scheme 1 would give 89.9%."
          and "92.7%" in course["grade"] and any("the higher of its 2" in line for line in course["top"]) and not course["wide"], {key: course[key] for key in ("grade", "top", "schemes")})
    check("a part of which only the best score counts says so, and the score left out is listed as not counted",
          any(row.startswith("Best midterm") and "only the best counts" in row for row in course["parts"]) and len(course["dropped"]) == 1 and course["dropped"][0].startswith("Midterm 1") and "not counted" in course["dropped"][0],
          {"parts": course["parts"], "dropped": course["dropped"], "scores": course["scores"]})
    picture(window, "5-the-higher-of-two-ways")

    # 7. The course whose gradebook the site keeps itself: the other place's copy of a mark is not added, and nothing is asked.
    go(window, "coursework")
    time.sleep(0.3)
    about(window, "BIO 201")
    wait_for(window, '(document.querySelector(".cw-course-page h2") || {}).textContent && document.querySelector(".cw-course-page .cw-held")')
    time.sleep(0.5)
    kept = seen(window, "held")
    check("a score of a part the site keeps itself is not added, the site's own total stands, and one line says so",
          "91.4%" in kept["grade"] and "estimate" not in kept["grade"].lower() and kept["held"].startswith("1 score at Gradescope is not added: Canvas keeps that part's scores itself") and kept["scores"] == [],
          {key: kept[key] for key in ("grade", "held", "parts", "scores")})
    press(window, "Show them", ".cw-course-page")
    time.sleep(0.4)
    shown = seen(window, "held shown")
    check("it is shown at a press, with the way to say it is a mark the site lacks", len(shown["scores"]) == 1 and shown["scores"][0].startswith("Midterm 1") and "41.5 / 50" in shown["scores"][0] and "Which part is it in?" in shown["scores"][0], shown["scores"])
    picture(window, "6-a-score-the-site-already-keeps")
    press(window, "Hide them", ".cw-course-page")

    # 8. Smaller windows: nothing runs off the side of the list, and each row is still one line.
    js(window, 'window.noir.coursework.open(""); true')
    go(window, "coursework")
    sizes = {}
    for width, height in ((1100, 760), (720, 640)):
        window.resize(width, height)
        time.sleep(0.9)
        at = seen(window, f"sizes {width}x{height}")
        sizes[f"{width}x{height}"] = not at["wide"] and at["rows"] == 7 and at["tallest"] <= 40
        picture(window, f"7-at-{width}-by-{height}")
    check("in a smaller window nothing runs off the side and a row is still one line", all(sizes.values()), sizes)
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
