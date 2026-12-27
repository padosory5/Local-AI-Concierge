"""Noir's own browser as a way in to Canvas, in the real window (23 December 2026).

The user asked whether Noir could not open a browser itself and check everything, in place of the helper they would
have to add to theirs by hand. This play opens a practice window and photographs what was built for it: the form, which
opens on that way; what it says before anything opens; its card once it reads; Home; and Home offering it where only a
calendar link is connected.

A practice window, put together the way `python -m concierge.ui.workspace --practice` puts it together: the real page, the
real bridge, and a practice Connections whose own browser is a made-up one that is signed in at once. No browser is
started, nothing is fetched, nothing is kept, and the computer's password store is never opened. The data folder is a
temporary one. So the window while it waits for a sign-in is not in these pictures: that is played by the tests of the
page (tests/test_workspace_reader.py) and, with the real browsers, by real_browser.py.

The window is asked for its own picture at each screen (PrintWindow, never a piece of the screen). A picture is kept only
when it is in the page's own colours. Links are written down, not opened.

    python evals/school/own-browser/real_window.py     # writes real_window.json and its pictures here, only if every check holds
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
HOME = Path(tempfile.mkdtemp(prefix="noir-own-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-own-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace  # noqa: E402
from concierge.connections import CATALOG  # noqa: E402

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
  const tidy = (text) => text.trim().replace(/\\s+/g, " ");
  const all = (pick, within = document) => [...within.querySelectorAll(pick)].map((one) => tidy(one.innerText));
  const one = (pick) => tidy((document.querySelector(pick) || { innerText: "" }).innerText);
  const card = [...document.querySelectorAll(".conn")].find((each) => tidy(each.innerText).startsWith("Canvas"));
  return { route: window.noir.app.route(), sheet: one("#layer .dialog"), sheetFacts: all("#layer .fact"), sheetFields: all("#layer .field-label"), sheetWarning: one("#layer .conn-weigh"),
    sheetBoxes: [...document.querySelectorAll("#layer input")].map((box) => [box.type, box.value, box.placeholder]), sheetButtons: all("#layer .dialog-foot button"), sheetSaid: all("#layer .part-quiet.bad"),
    card: card ? { status: all(".status", card)[0] || "", facts: all(".fact", card), buttons: all("button", card), quiet: all(".part-quiet", card), notice: all(".notice", card) } : null,
    stand: all(".home-stand .stand-row"), standFine: all(".home-stand .side-fine"), offer: all(".side-offer"), rows: all(".panel.due .due-row .due-title"), bad: all(".panel.due .part-quiet.bad"), toasts: all(".toast"),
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


def look(window):
    way = CATALOG["canvas"].way("own")
    check("the page is ready", wait_for(window, "Boolean(window.noir && window.noir.store && window.noir.store.isReady())"))
    js(window, "window.__errors = []; window.addEventListener('error', (event) => window.__errors.push(String(event.message))); window.addEventListener('unhandledrejection', (event) => window.__errors.push(String(event.reason)));")
    wait_for(window, "Boolean(window.noir.connections.told())")
    time.sleep(0.6)

    # 1. Nothing connected: the form opens on Noir's own browser, the place's first way in, and asks nothing for it.
    go(window, "connections")
    check("with nothing connected the card offers to connect", press(window, "Connect Canvas"))
    time.sleep(0.9)
    form = seen(window, "1 the form")
    check("the form opens on Noir's own browser and asks nothing there: no address, no token, no password",
          way.label in form["sheet"] and way.about in form["sheet"] and form["sheetBoxes"] == [] and form["sheetButtons"][-1] == "Continue" and any(way.reads in fact for fact in form["sheetFacts"]),
          {key: form[key] for key in ("sheetBoxes", "sheetButtons", "sheetFacts")})
    picture(window, "1-the-form-opens-on-noirs-own-browser", under_a_sheet=True)

    # 2. Continue: what the way says of itself before anything opens, and the one thing it asks for.
    press(window, "Continue", within="#layer")
    time.sleep(0.9)
    sheet = seen(window, "2 what it says first")
    check("its sheet says every line of what it does first, with the warning, and asks only for the school's address",
          way.consent.title in sheet["sheet"] and sheet["sheetFacts"] == [f"{label} {text}" for label, text in way.consent.told] and sheet["sheetWarning"] == way.consent.warning
          and sheet["sheetFields"] == ["Your school's Canvas address"] and [box[0] for box in sheet["sheetBoxes"]] == ["text", "checkbox"] and sheet["sheetButtons"][-1] == way.consent.go,
          {key: sheet[key] for key in ("sheetFields", "sheetBoxes", "sheetButtons", "sheetWarning")})
    picture(window, "2-what-it-says-before-anything-opens", under_a_sheet=True)
    fits = got(window, """JSON.stringify((() => { const pane = document.querySelector("#layer .dialog").getBoundingClientRect(); const press = [...document.querySelectorAll("#layer .dialog-foot button")].pop().getBoundingClientRect();
      return { pane: [Math.round(pane.top), Math.round(pane.bottom)], press: Math.round(press.bottom), tall: window.innerHeight }; })())""")
    check("the sheet is never taller than the window: its button is in view however long it is", fits["pane"][0] >= 0 and fits["pane"][1] <= fits["tall"] and fits["press"] <= fits["tall"], fits)
    js(window, "document.querySelector('#layer .dialog-body').scrollTop = 99999; true")
    time.sleep(0.5)
    picture(window, "3-the-address-and-the-yes", under_a_sheet=True)

    # 3. Nothing opens until the box is ticked. Then the address and the yes: a practice run's made-up browser is signed in at once.
    press(window, way.consent.go, within="#layer")
    time.sleep(0.5)
    unticked = seen(window, "3 unticked")
    check("nothing is set up until the box is ticked", unticked["sheetSaid"] == ["Tick the box first: nothing opens until you have."] and way.consent.title in unticked["sheet"], unticked["sheetSaid"])
    js(window, """(() => { const boxes = [...document.querySelectorAll('#layer input')]; const address = boxes.find((one) => one.type !== 'checkbox'); const tick = boxes.find((one) => one.type === 'checkbox');
      address.value = 'canvas.practice.example'; address.dispatchEvent(new Event('input', { bubbles: true })); tick.checked = true; tick.dispatchEvent(new Event('change', { bubbles: true })); return true; })()""")
    press(window, way.consent.go, within="#layer")
    wait_for(window, """Boolean((window.noir.connections.told().connections.find((one) => one.key === "canvas") || { state: {} }).state.connected)""")
    time.sleep(1.2)
    card = seen(window, "4 its card")
    check("connected, its card says it reads by itself, by which way, the site, and when next; and offers Read now, Change and Disconnect",
          card["card"] and card["card"]["status"] == "Reading by itself" and f"Connected by {way.label}" in card["card"]["facts"] and any(fact.startswith("canvas.practice.example Read") for fact in card["card"]["facts"])
          and any("next about" in fact and "while Noir is open" in fact for fact in card["card"]["facts"]) and card["card"]["buttons"] == ["Read now", "Change", "Disconnect"] and not card["sheet"] and not card["errors"], card["card"])
    picture(window, "4-its-card-reading-by-itself")

    # 4. Home: read whole, so where the user stands is said, and no fuller way is offered.
    go(window, "home")
    home = seen(window, "5 home")
    check("Home says where the user stands, as read by Noir's own browser, and offers nothing more", len(home["stand"]) >= 3 and len(home["rows"]) >= 3 and home["offer"] == [] and home["bad"] == [] and not home["errors"],
          {key: home[key] for key in ("stand", "standFine", "offer", "rows", "bad", "errors")})
    picture(window, "5-home-read-by-noirs-own-browser")

    # 5. Connected by the calendar link alone: Home offers this way, the one that asks least, and its sheet has the address filled in.
    js(window, """window.__set = null; (async () => { const api = window.pywebview.api; await api.disconnect("canvas");
      const done = await api.connect("canvas", "feed", { link: "https://canvas.practice.example/feeds/calendars/user_made-up.ics" }); window.noir.connections.heard(done.listing); window.__set = Boolean(done && done.ok); })(); true""")
    wait_for(window, "window.__set !== null")
    go(window, "home")
    linked = seen(window, "6 home with the link alone")
    says = f"{way.offer}, Canvas shows Noir your grade in each course, every assignment and what each one asks."
    check("with only the calendar link Home says what it can't tell and offers Noir's own browser in one sentence",
          any(says in offer and "Read Canvas that way" in offer for offer in linked["offer"]) and linked["stand"] == [] and any("calendar link" in line for line in linked["standFine"]), {key: linked[key] for key in ("offer", "standFine", "stand")})
    picture(window, "6-home-offers-it-where-only-the-calendar-link-is-connected")
    press(window, "Read Canvas that way")
    time.sleep(0.9)
    offered = seen(window, "7 the offer's sheet")
    check("the offer opens that way's sheet with the address filled in from the link's host, and connects nothing by itself",
          way.consent.title in offered["sheet"] and ["text", "canvas.practice.example"] == [box[:2] for box in offered["sheetBoxes"] if box[0] == "text"][0]
          and got(window, """JSON.stringify(window.noir.connections.told().connections.find((one) => one.key === "canvas").state.way)""") == "feed", offered["sheetBoxes"])
    js(window, "document.querySelector('#layer .dialog-body').scrollTop = 99999; true")
    time.sleep(0.5)
    picture(window, "7-the-address-is-filled-in-from-the-link", under_a_sheet=True)
    press(window, "Cancel", within="#layer")
    time.sleep(0.5)

    # 6. Two smaller windows: nothing runs off the side of its card.
    js(window, """window.__set = null; (async () => { const done = await window.pywebview.api.connect("canvas", "own", { address: "canvas.practice.example", agreed: true }); window.noir.connections.heard(done.listing); window.__set = Boolean(done && done.ok); })(); true""")
    wait_for(window, "window.__set !== null")
    go(window, "connections")
    for name, (wide, tall) in (("8-its-card-at-1100", (1100, 760)), ("9-its-card-at-the-smallest", workspace.SMALLEST)):
        window.resize(wide, tall)
        time.sleep(1.0)
        small = seen(window, f"sizes {name}")
        check(f"nothing runs off the side at {wide} by {tall}", not small["wide"] and small["card"] and small["card"]["status"] == "Reading by itself", {"wide": small["wide"], "size": small["size"]})
        picture(window, name)
    check("nothing was opened in a browser, and the page reported no error", links == [] and not seen(window, "end")["errors"], {"links": links})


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
