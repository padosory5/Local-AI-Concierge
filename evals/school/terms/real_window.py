"""This term's courses, the terms before it, a course's whole work and whose a grade is, in the real window (23 December 2026).

The user, on their own school work: courses of quarters long over stood on the Assignments page and under Grades, "I can't
see my overall score still", "the assignments for each course are not all showing up", and a final's bubble sheet stood
under To hand in. This play opens a practice window and photographs what was built for it.

A practice window, put together the way `python -m concierge.ui.workspace --practice` puts it together: the real page, the
real bridge, and a practice Connections whose made-up Canvas is read "Through your browser" and whose made-up Gradescope
is checked, each connected by the call the page's own sheet makes. Both list a course of the term before. Nothing is
fetched, no browser is touched, nothing is kept and the computer's password store is never opened. The data folder is a
temporary one. No model and no plan is asked anything, and nothing here is anybody's real course.

The window is asked for its own picture at each screen (PrintWindow, never a piece of the screen). A picture is kept only
when it is in the page's own colours. Links are written down, not opened.

    python evals/school/terms/real_window.py     # writes real_window.json and its pictures here, only if every check holds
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
HOME = Path(tempfile.mkdtemp(prefix="noir-terms-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-terms-made-"))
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
  return { route: window.noir.app.route(), say: one(".h-say"), week: one(".h-week"), rows: all(".panel.due .due-row .due-title"), dueCourses: [...new Set(all(".panel.due .due-course"))],
    stand: all(".home-stand .stand-row"), standFine: all(".home-stand .side-fine"), offer: all(".side-offer"), news: all(".home-news .news-row"),
    term: one(".cw-term"), menu: all(".menu .menu-item"), courses: all(".cw-course-row"), by: all(".cw-grade-by"), titles: all(".cw-row .cw-title"), subs: all(".cw-row .cw-sub"), tags: all(".cw-row .due-tag.sort"),
    filters: all(".cw-filters button"), filterOn: all(".cw-filters button.on"), title: one(".cw-top h2"), stood: one(".cw-stand"), cwTabs: all(".cw-tab"), cwOffer: all(".cw-offer"),
    sheetTitle: one(".cw-course-page h2"), grade: one(".cw-course-page .cw-scored"), sheetHeads: all(".cw-course-page .cw-head"), weights: all(".cw-course-page .cw-weights"), sharesFrom: all(".cw-shares-from"),
    work: all(".cw-work"), cant: all(".cw-course-page .site-cant"), dialog: one("#layer .dialog h3, #layer .dialog h2, #layer .dialog .dialog-title"),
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
    now, before = terms.practice_names(NOW)
    report["terms"] = {"now": now, "before": before}

    # Both places, each by the call the page's own sheet makes once its box is ticked, then a Space for each course of this term.
    js(window, """window.__set = null; (async () => {
      const api = window.pywebview.api, noir = window.noir;
      await api.connect("canvas", "browser", { agreed: true });
      const done = await api.connect("gradescope", "check", { agreed: true });
      noir.connections.heard(done.listing);
      for (const course of noir.courses.missing()) noir.courses.make(course, "");
      window.__set = { ok: Boolean(done && done.ok), spaces: noir.store.all("spaces").map((one) => one.name), offered: noir.courses.list().map((one) => one.name || one.course || one) };
    })(); true""")
    wait_for(window, "Boolean(window.__set)")
    time.sleep(0.8)
    report["set up"] = got(window, "JSON.stringify(window.__set)")
    check("both places connect, and a Space is offered only for a course of this term", report["set up"]["ok"] and not any("CHEM" in str(name) for name in report["set up"]["spaces"]), report["set up"])

    # 1. Home: where the user stands, this term's courses only, each grade said as whose it is.
    go(window, "home")
    home = seen(window, "home")
    check("Home says where the user stands in this term's courses, and nothing of a term that is over is on it",
          len(home["stand"]) >= 3 and any("MATH 240" in row and "noir" in row.lower() for row in home["stand"]) and not any("CHEM 142" in row for row in [*home["stand"], *home["rows"], *home["dueCourses"], *home["news"]])
          and any("Noir" in line and "sum" in line for line in home["standFine"]) and not home["offer"] and not home["errors"], {key: home[key] for key in ("say", "week", "rows", "dueCourses", "stand", "standFine", "offer", "news", "errors")})
    picture(window, "1-home-where-you-stand")

    # 2. Assignments: this term, every course's work, with the term to choose at the top.
    go(window, "coursework")
    time.sleep(0.5)
    here = seen(window, "assignments, this term")
    check("Assignments lists this term's courses with all their work, each grade said as whose it is, and names the term",
          here["term"].startswith(now) and not any("CHEM 142" in row for row in here["courses"]) and {"BIO 201", "MATH 240", "ENGL 110"} <= {row.split(" ")[0] + " " + row.split(" ")[1] for row in here["courses"]}
          and "Midterm bubble" in here["titles"] and any("noir" in word.lower() for word in here["by"]) and not here["errors"], {key: here[key] for key in ("term", "courses", "by", "titles", "tags", "filters", "errors")})
    picture(window, "2-assignments-this-term")

    pick(window, "Exams")
    time.sleep(0.4)
    exams = seen(window, "exams, this term")
    pick(window, "To hand in")
    time.sleep(0.4)
    owed = seen(window, "to hand in, this term")
    check("an exam with nothing to hand in is under Exams with its score, and never under To hand in",
          "Midterm bubble" in exams["titles"] and "Midterm 1" in exams["titles"] and "Midterm bubble" not in owed["titles"] and "Midterm 1" not in owed["titles"] and len(owed["titles"]) >= 3 and not owed["errors"],
          {"exams": exams["titles"], "to hand in": owed["titles"]})
    picture(window, "3-to-hand-in-this-term")
    pick(window, "All")

    # 3. The term chooser, and a term that is over.
    js(window, "document.querySelector('.cw-term').click(); true")
    time.sleep(0.4)
    menu = seen(window, "the term chooser")
    check("the chooser offers this term and each one before it by name", len(menu["menu"]) == 2 and menu["menu"][0].startswith(now) and "now" in menu["menu"][0] and menu["menu"][1] == before, menu["menu"])
    picture(window, "4-the-term-chooser")
    pick(window, before)
    time.sleep(0.5)
    past = seen(window, "a term that is over")
    check("a term that is over lists its own courses, with the final grade and what each place kept of it",
          past["term"].startswith(before) and len(past["courses"]) == 1 and "CHEM 142" in past["courses"][0] and "86.2" in past["courses"][0] and any("final" in word.lower() for word in past["by"])
          and set(past["titles"]) == {"Problem set 6", "Lab safety quiz", "Extra credit reflection", "Final"} and not past["errors"], {key: past[key] for key in ("term", "courses", "by", "titles", "subs", "tags", "filters", "errors")})
    picture(window, "5-a-term-that-is-over")
    pick(window, "To hand in")
    time.sleep(0.4)
    gone = seen(window, "to hand in, a term that is over")
    check("nothing of a term that is over is to hand in", gone["titles"] == [] and not gone["errors"], gone["titles"])
    pick(window, "All")
    js(window, "document.querySelector('.cw-term').click(); true")
    time.sleep(0.3)
    pick(window, now)
    time.sleep(0.4)

    # 4. A course whose site shows each score and no total: Noir's sum, said as Noir's, and the syllabus's own shares.
    # "About this course" is the button after the course's own row.
    js(window, """(() => { const row = [...document.querySelectorAll(".cw-course-row")].find((one) => one.innerText.includes("MATH 240")); const node = row && row.nextElementSibling;
      if (node && node.classList.contains("cw-about")) node.click(); return Boolean(node); })()""")
    wait_for(window, "Boolean(document.querySelector('.cw-course-page'))")
    time.sleep(0.6)
    course = seen(window, "a course with no total")
    check("a course that shows no total says Noir's sum as Noir's, and how the grade is made up by the syllabus's own shares",
          "Calculus" in course["sheetTitle"] and "noir" in course["grade"].lower() and "95.0" in course["grade"] and any("syllabus" in line.lower() for line in [*course["weights"], *course["sharesFrom"]])
          and any("Problem sets" in line and "40" in line for line in course["weights"]) and not course["errors"], {key: course[key] for key in ("sheetTitle", "grade", "sheetHeads", "weights", "sharesFrom", "work", "cant", "errors")})
    picture(window, "6-a-course-with-noirs-sum-and-the-syllabus-shares")

    # 5. The course site connected only by its calendar link, as the user's is: the fuller way in is offered, and pressed it only opens its sheet.
    js(window, """window.__feed = null; (async () => {
      const api = window.pywebview.api, noir = window.noir;
      await api.disconnect("canvas");
      const done = await api.connect("canvas", "feed", { link: "https://canvas.practice.example/feeds/calendars/user_made_up.ics" });
      noir.connections.heard(done.listing);
      window.__feed = { ok: Boolean(done && done.ok), way: done.listing.connections.find((one) => one.key === "canvas").state.way };
    })(); true""")
    wait_for(window, "Boolean(window.__feed)")
    time.sleep(0.8)
    report["by its calendar link"] = got(window, "JSON.stringify(window.__feed)")
    go(window, "home")
    time.sleep(0.5)
    offered = seen(window, "home, by the calendar link")
    check("with only the calendar link, Home says why no grade shows and offers the way that reads the course whole",
          report["by its calendar link"]["way"] == "feed" and len(offered["offer"]) == 1 and "grade" in offered["offer"][0] and not offered["errors"], {key: offered[key] for key in ("stand", "standFine", "offer", "errors")})
    picture(window, "7-home-offers-the-fuller-way-in")
    pressed = js(window, """(() => { const node = document.querySelector(".side-offer button"); if (node) node.click(); return Boolean(node); })()""")
    wait_for(window, "Boolean(document.querySelector('#layer .dialog'))", 5)
    sheet = got(window, "JSON.stringify((document.querySelector('#layer .dialog') || { innerText: '' }).innerText)")
    still = got(window, "JSON.stringify(window.noir.connections.told().connections.find((one) => one.key === 'canvas').state.way)")
    time.sleep(0.8)  # the sheet fades in: photographed at once, the picture was the dimmed page with no sheet on it
    check("pressed, it opens the sheet that says what is read and connects nothing by itself", bool(pressed) and "through your browser" in sheet.lower() and still == "feed", {"sheet": sheet[:400], "way": still})
    picture(window, "8-the-sheet-before-anything-is-set-up", under_a_sheet=True)
    js(window, """(() => { const node = [...document.querySelectorAll("#layer .dialog button")].find((one) => /^(Cancel|Not now|Close)$/.test(one.innerText.trim())); if (node) node.click(); return Boolean(node); })()""")
    time.sleep(0.4)

    # A smaller window: nothing runs off the side.
    sizes = {}
    for name, (width, height) in (("1100 by 760", (1100, 760)), ("the smallest it can be", workspace.SMALLEST)):
        window.resize(width, height)
        time.sleep(1.0)
        go(window, "coursework")
        time.sleep(0.5)
        small = seen(window, f"assignments at {name}")
        sizes[name] = not small["wide"] and bool(small["term"]) and len(small["courses"]) >= 3 and not small["errors"]
        report["seen"][f"sizes {name}"] = {key: small[key] for key in ("wide", "size", "term", "errors")} | {"courses": len(small["courses"])}
        picture(window, f"9-assignments-{width}x{height}")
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
print(json.dumps({"fails": {name: one for name, one in report["checks"].items() if not one["holds"]}, "sizes": {name: one for name, one in report["seen"].items() if name.startswith("sizes")}}, indent=1, ensure_ascii=False)[:6000])
print(json.dumps({"checks": {name: one["holds"] for name, one in report["checks"].items()}, "pictures": {name: one["kept"] for name, one in report["pictures"].items()}, "set up": report.get("set up"), "error": report.get("error"), "trace": report.get("trace")}, indent=1, ensure_ascii=False)[:9000])
print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {MADE}")
shutil.rmtree(HOME, ignore_errors=True)
sys.exit(0 if whole else 1)
