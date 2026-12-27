"""The Ink look and the four tabs, in the real window (22 December 2026).

A practice window, put together the way `python -m concierge.ui.workspace --practice` puts it together: the
real page, the real bridge, and a practice Connections whose Canvas is made up, so nothing is fetched, nothing
is kept and the computer's password store is never touched. The data folder is a temporary one. No model is
asked anything (a practice run has no runtime, and says so).

The play connects the made-up Canvas by the same call the page's own form makes, goes to each of the four
tabs and to the pages that left the side list, and asks the window for its own picture at each (PrintWindow,
never a piece of the screen), at the size it opens at and at two smaller ones. A picture is kept only when it
is in the page's own colours. Links are written down, not opened.

    python evals/ui/ink/real_window.py        # writes real_window.json and its pictures here, only if every check holds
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
HOME = Path(tempfile.mkdtemp(prefix="noir-ink-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-ink-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace  # noqa: E402

LINK = "https://canvas.made-up-school.test/feeds/calendars/user_made_up.ics"  # made up: a practice run fetches nothing
OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
TABS = ["Home", "Assignments", "Workflow", "Settings"]
UNDER = {"connections": "Settings", "agents": "Settings", "skills": "Settings", "spaces": "Settings", "activity": "Workflow"}
report = {"pictures": {}, "checks": {}, "seen": {}}
q = json.dumps
closed = threading.Event()
links = []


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
  return { route: window.noir.app.route(), tabs: all("#sidebar .nav-item"), lit: all("#sidebar .nav-item.on"), side: one("#sidebar"), foot: all("#sidebar .side-line"),
    page: page ? page.className : "", back: one("#content .back"), title: one("#content .page-title h1") || one("#content .h-say"), say: one(".h-say"), day: one(".h-day"),
    first: one(".panel.first"), due: Boolean(document.querySelector(".panel.due")), rows: document.querySelectorAll(".panel.due .due-row").length,
    sets: all(".set h2"), advanced: one(".set-adv"), top: Boolean(document.getElementById("top")), errors: window.__errors || [],
    wide: document.documentElement.scrollWidth > document.documentElement.clientWidth, size: [window.innerWidth, window.innerHeight],
    serif: getComputedStyle(document.querySelector("#sidebar .brand")).fontFamily, drawnSerif: document.fonts.check('40px "Instrument Serif"'),
    ground: getComputedStyle(document.body).backgroundColor };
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
    check("it opens on Home, with four tabs and nothing else in the side list", opened["route"] == "home" and opened["tabs"] == TABS and opened["lit"] == ["Home"]
          and opened["side"].split("\n")[:5] == ["Noir", *TABS] and not opened["top"], {key: opened[key] for key in ("route", "tabs", "lit", "side", "top")})
    check("with nothing connected Home has the one thing to do first", opened["say"] == "Nothing needs you." and opened["first"].startswith("Start with your school") and not opened["due"], {"say": opened["say"], "first": opened["first"]})
    check("the serif shipped with the page is the one drawn", opened["drawnSerif"] is True and "Instrument Serif" in opened["serif"] and opened["ground"] == "rgb(14, 14, 16)", {key: opened[key] for key in ("serif", "drawnSerif", "ground")})
    check("a practice run says at the foot that nothing is kept and tasks can't be started", opened["foot"] == ["Tasks can't be started", "Practice run: nothing is kept"], opened["foot"])
    picture(window, "1-home-nothing-connected")

    # The made-up Canvas is connected by the call the page's own form makes, and the page is told as its form tells it.
    js(window, f"""window.__connected = null; (async () => {{ const done = await window.pywebview.api.connect("canvas", "feed", {{ link: {q(LINK)} }});
      if (done && done.listing) window.noir.connections.heard(done.listing); window.__connected = {{ ok: Boolean(done && done.ok), why: (done && done.why) || "" }}; }})(); true""")
    wait_for(window, "Boolean(window.__connected)")
    told = got(window, "JSON.stringify(window.__connected)")
    time.sleep(1.0)
    home = seen(window, "home")
    check("with a place connected the headline says the week and the list is under it", bool(told and told.get("ok")) and "This week:" in home["say"] and home["due"] and home["rows"] > 0 and not home["first"],
          {"connected": told, "say": home["say"], "rows": home["rows"]})
    picture(window, "2-home")
    for at, (route, title) in enumerate((("coursework", "Assignments"), ("operations", "Workflow"), ("settings", "Settings")), start=3):
        go(window, route)
        now = seen(window, route)
        check(f"the {title} tab draws its screen and lights itself", now["lit"] == [title] and now["title"] == title and now["back"] == "" and not now["errors"], {key: now[key] for key in ("lit", "title", "back", "errors")})
        picture(window, f"{at}-{title.lower()}")
    settings = report["seen"]["settings"]
    check("Settings says the school, what does the work and the workspace, and leads to the pages that left the side list",
          settings["sets"] == ["Your school", "The AI that does the work", "This workspace"] and settings["advanced"].startswith("Advanced: Agents"), {"sets": settings["sets"], "advanced": settings["advanced"]})
    under = {}
    for route, tab in UNDER.items():
        go(window, route)
        now = seen(window, route)
        under[route] = now["lit"] == [tab] and now["back"] == tab and bool(now["title"]) and not now["errors"]
    check("every page that left the side list still opens under its tab, with the way back", all(under.values()), under)
    go(window, "connections")
    picture(window, "6-connections-under-settings")

    # Smaller windows: nothing runs off the side, and below 940 wide the side list folds to its four icons.
    sizes = {}
    for name, (width, height) in (("1100 by 760", (1100, 760)), ("the smallest it can be", workspace.SMALLEST)):
        window.resize(width, height)
        time.sleep(1.0)
        for route in ("home", "operations", "settings"):
            go(window, route)
            now = seen(window, f"{route} at {name}")
            sizes[f"{route} at {name}"] = not now["wide"] and now["tabs"] and not now["errors"]
            picture(window, f"7-{route}-{width}x{height}")
    check("in a smaller window nothing runs off the side", all(sizes.values()), sizes)
    check("no error on the page, and nothing was opened in a browser", not got(window, "JSON.stringify(window.__errors)") and links == [], {"links": links})


class Played(workspace.Bridge):
    def open_link(self, link):  # written down, not opened
        links.append(link)
        return True


bridge = Played(SavedWorkspace(None))  # a practice run, as --practice makes it: its Connections are a practice's own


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
print(json.dumps({"checks": report["checks"], "pictures": report["pictures"], "error": report.get("error"), "trace": report.get("trace")}, indent=1, ensure_ascii=False)[:9000])
print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {MADE}")
shutil.rmtree(HOME, ignore_errors=True)
sys.exit(0 if whole else 1)
