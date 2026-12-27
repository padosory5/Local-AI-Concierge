"""A Panopto sign-in that goes wrong, in the real window (24 December 2026).

The user's own first real sign-in ended on "This isn't the sign-in Noir is waiting for": their API client was of the desktop type.
This play opens the real window on a temporary data folder and goes through what is said now: the form's word on the Client type;
Sign in pressed twice, which is one sign-in; an error sent back with no mark of the sign-in, on the card; an older tab; a sign-in
turned down; and the one that works, in the first tab. Panopto is the tests' stand-in inside this program, Noir's password store is
memory, and no browser is opened: the address is written down and this play asks what a browser would. No model is asked anything.

    python evals/school/panopto-sign-in/real_window.py     # writes real_window.json and its pictures here, only if every check holds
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
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
HOME = Path(tempfile.mkdtemp(prefix="noir-sign-in-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-sign-in-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.browser import Helper, MemoryRegistry  # noqa: E402
from concierge.connections import Connections, MemoryKeys, panopto  # noqa: E402
from concierge.plans import Plans  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace  # noqa: E402
from tests.test_panopto import CLIENT_ID, CLIENT_SECRET, CODE, Panopto, browser, free_port  # noqa: E402

OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
report = {"pictures": {}, "checks": {}, "browser": {}, "card": {}}
q = json.dumps
closed = threading.Event()
opened = []
door = Panopto()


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


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name, share=0.5):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Kept only when it is in the page's own colours:
    where white paper lies on the page, a smaller `share` of it is the page's own ground."""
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
    keep = bool(drawn) and own > share
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "size": [width, height], "share in the page's own colours": round(own, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")
    return keep


CARD = """JSON.stringify((() => { const text = (node) => (node ? node.textContent.trim().replace(/\\s+/g, " ") : "");
  const card = [...document.querySelectorAll(".conn")].find((one) => text(one.querySelector("h2")) === "Panopto"); card.scrollIntoView({ block: "center" });
  return { status: text(card.querySelector(".status")), notice: text(card.querySelector(".notice")), bad: [...card.querySelectorAll(".bad")].map(text), buttons: [...card.querySelectorAll("button")].map(text),
    inside: [...card.querySelectorAll("p, button")].every((one) => one.getBoundingClientRect().right <= card.getBoundingClientRect().right + 1) }; })())"""


def card(window, name):
    time.sleep(0.5)
    report["card"][name] = got(window, CARD)
    return report["card"][name]


def press(window, words, within=".conn"):
    return js(window, f"""(() => {{ const node = [...document.querySelectorAll({q(within)})].filter((one) => {q(within)} !== ".conn" || one.querySelector("h2").innerText.trim().toLowerCase() === "panopto").flatMap((one) => [...one.querySelectorAll("button")]).find((one) => one.innerText.trim() === {q(words)} && !one.disabled);
      if (node) node.click(); return Boolean(node); }})()""")


def fill(window, client=CLIENT_ID):
    """The form opened, filled in and signed in with, as a person does it."""
    press(window, "Connect Panopto")
    time.sleep(0.5)
    for at, value in enumerate(("school.panopto.test", client, CLIENT_SECRET)):
        js(window, f"""(() => {{ const box = [...document.querySelectorAll("#layer .field input")][{at}]; box.value = {q(value)}; box.dispatchEvent(new Event("input", {{ bubbles: true }})); }})()""")


def mark(address):
    return parse_qs(urlsplit(address).query)["state"][0]


def visit(name, query):
    page = browser(f"http://localhost:{panopto.PORT}/redirect{query}")[1]
    report["browser"][name] = page[page.index("<p>") + 3:page.index("</p>")]
    return report["browser"][name]


def look(window):
    check("the page is ready", wait_for(window, "Boolean(window.noir && window.noir.store && window.noir.store.isReady())"))
    js(window, "window.__errors = []; window.addEventListener('error', (event) => window.__errors.push(String(event.message))); window.addEventListener('unhandledrejection', (event) => window.__errors.push(String(event.reason))); true")
    js(window, "window.noir.app.go('connections')")
    wait_for(window, "Boolean(window.noir.connections.told())")
    time.sleep(0.6)

    # 1. The form says the type matters, beside the type itself.
    fill(window)
    form = js(window, 'document.querySelector("#layer").innerText')
    check("the form says another Client type won't work", "With another Client type the sign-in won't work." in form and "Server-side Web Application" in form)
    js(window, """(() => { const line = document.querySelector("#layer .conn-make"); if (line) line.scrollIntoView({ block: "center" }); })()""")
    time.sleep(0.4)
    picture(window, "1-the-form", share=0.1)

    # 2. Signed in twice with the same typed: one sign-in, so both tabs are the same one.
    press(window, "Sign in to Panopto", "#layer")
    wait_for(window, 'document.querySelector("#layer").hidden')
    check("the card waits, with nothing said to be wrong", card(window, "waiting")["status"] == "Waiting for your sign-in" and report["card"]["waiting"]["bad"] == [], report["card"]["waiting"])
    press(window, "Open the sign-in again")
    time.sleep(0.5)
    check("opened again, it is the same sign-in", len(opened) == 2 and opened[0] == opened[1])

    # 3. An error with no mark of this sign-in: what a client made wrongly most likely comes to.
    said = visit("an error, no mark", "?error=unauthorized_client")
    sent = card(window, "sent back")
    check("the browser says it didn't sign in and to go back to Noir", "sign you in. Go back to Noir" in said, said)
    check("the card names the Client type to check, and goes on waiting", sent["status"] == "Waiting for your sign-in" and len(sent["bad"]) == 1 and "Client type must be Server-side Web Application" in sent["bad"][0] and sent["buttons"] == ["Open the sign-in again", "Stop waiting"] and sent["inside"], sent)
    picture(window, "2-sent-back-with-an-error")

    # 4. Another client typed: a new sign-in, and the older tab is told it is old.
    press(window, "Stop waiting")
    time.sleep(0.4)
    fill(window, "made-up-client-0043")
    press(window, "Sign in to Panopto", "#layer")
    wait_for(window, 'document.querySelector("#layer").hidden')
    said = visit("an older tab", f"?code={CODE}&state={mark(opened[0])}")
    check("an older tab is told it is one, and nothing is taken from it", "earlier sign-in" in said and door.asked == [] and "newest tab" in card(window, "an older tab")["bad"][0], report["card"]["an older tab"])

    # 5. Turned down with this sign-in's own mark: the wait is over, and why is on the card.
    said = visit("turned down", f"?error=invalid_request&state={mark(opened[-1])}")
    down = card(window, "turned down")
    check("a sign-in turned down says what to check, with the way to start again", down["status"] == "Not connected" and "Client type must be" in down["bad"][0] and down["buttons"] == ["Connect Panopto"] and "it says why" in said, down)
    picture(window, "3-turned-down")
    check("nothing of all that was kept", places._keys.held == {} and not (DATA / "connections.json").exists() and door.asked == [])

    # 6. And the one that works.
    fill(window)
    press(window, "Sign in to Panopto", "#layer")
    wait_for(window, 'document.querySelector("#layer").hidden')
    visit("no answer at all", "")
    check("a visit with nothing in it is said too", card(window, "nothing in it")["bad"][0].startswith("Your browser came back without the sign-in"), report["card"]["nothing in it"])
    said = visit("signed in", f"?code={CODE}&state={mark(opened[-1])}")
    check("the right answer is still taken, and the note is gone", "is connected to Noir" in said and card(window, "connected")["status"] == "Connected" and report["card"]["connected"]["bad"] == [], report["card"]["connected"])
    check("no error on the page, and the secret nowhere on it", not got(window, "JSON.stringify(window.__errors)") and CLIENT_SECRET not in js(window, "document.documentElement.outerHTML"))


class Played(workspace.Bridge):
    """The window's real bridge, but that an address is written down, not opened."""

    def open_link(self, link):
        opened.append(link)
        return True


DATA = HOME / "NoirAgents"
DATA.mkdir(parents=True)
panopto.PORT = free_port()  # the sign-in comes back to a port of this play's own
bridge = Played(SavedWorkspace(DATA / "workspace.json"))
bridge._plans = Plans(practice=True)  # no plan's app is started
places = bridge._connections = Connections(path=DATA / "connections.json", keys=MemoryKeys(), get=door, helper=Helper(DATA / "school", registry=MemoryRegistry(), here=True, python="python"))
places.watch(bridge._told_places)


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
window.events.closed += places.stop
webview.start(play, window)

whole = bool(report.get("ran to its end")) and all(one["holds"] for one in report["checks"].values()) and all(one["kept"] for one in report["pictures"].values())
report["every check holds"] = whole
if whole:
    for old in HERE.glob("[1-9]-*.png"):
        old.unlink()
    for file in sorted(MADE.glob("*.png")):
        shutil.copyfile(file, HERE / file.name)
    (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False).replace(json.dumps(str(HOME))[1:-1], "<home>"), encoding="utf-8")
print(json.dumps({"fails": {name: one for name, one in report["checks"].items() if not one["holds"]}}, indent=1, ensure_ascii=False)[:6000])
print(json.dumps({"checks": {name: one["holds"] for name, one in report["checks"].items()}, "pictures": {name: one["kept"] for name, one in report["pictures"].items()}, "error": report.get("error"), "trace": report.get("trace")}, indent=1, ensure_ascii=False))
if not whole:
    (MADE / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {MADE}")
shutil.rmtree(HOME, ignore_errors=True)
sys.exit(0 if whole else 1)
