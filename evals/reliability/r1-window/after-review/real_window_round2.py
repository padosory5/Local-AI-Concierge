"""R1, milestone 3, in the real window after the second review's fixes (19 December 2026). No model is asked
anything: a copy of the data folder the play of 17 December left is opened in the real window, with the real
bridge and engine behind it, and the page's own buttons, tabs and cards are pressed by script.

  1. A version asked for by its id is shown each time it is asked for: Open on the incomplete run's card, the
     tab of the other version, back to Operations, Open on the same card again; then the same version asked
     for once more without leaving the page (what a panel's "Open the review" does).
  2. The panel that opens from a "Result deleted" card says the result was deleted, not that the run ended
     without one, and its head does not call the review "Not reached".
  3. The panel of a run that ended after its task was cancelled does not call the window's own sentence
     what the engine said.
  4. The review asked for with no version named (a block's Review) opens on the version the task waits on,
     not on a tab picked on an earlier visit. (Until the third look of 19 December this check held the
     opposite, that the page stayed where the user had left it; the reviewer showed why that was wrong.)

    python real_window_round2.py <the data folder of 17 December>
"""
import ctypes
import json
import os
import shutil
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = Path(sys.argv[1])
HOME = Path(tempfile.mkdtemp(prefix="noir-r1-window-r2-"))
shutil.copytree(SOURCE / "NoirAgents", HOME / "NoirAgents")
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(HERE.parents[3]))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

TASKS = json.loads((HERE / "real_window_after.json").read_text(encoding="utf-8"))["tasks"]
OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)
report = {"opened a copy of": str(SOURCE), "home": str(HOME), "steps": [], "pictures": {}}
told = []
q = json.dumps

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason)));"
REVIEW = """(() => { const t = %s, bar = document.querySelector('.review-bar'); if (!bar) return JSON.stringify({ none: t(document.getElementById('content')).slice(0, 200) });
  return JSON.stringify({ route: window.noir.app.route().split('/').length, pill: t(bar.querySelector('.status')), meta: t(bar.querySelector('.review-by .block-meta')).split(' · ')[0],
    buttons: [...bar.querySelectorAll('button')].map((x) => t(x) + (x.disabled ? ' (off)' : '')).filter(Boolean),
    tabs: [...document.querySelectorAll('.review-tools .segment')].map((x) => t(x) + (x.getAttribute('aria-pressed') === 'true' ? ' (shown)' : '')) }); })()""" % T
CARD = """(() => { const t = %s, cards = [...document.querySelectorAll('.outc')].filter((c) => t(c.querySelector('.outc-title')) === %%s && (!%%s || c.className.includes(%%s)));
  if (!cards.length) return 'no card'; const card = cards[0]; if (%%s) { const b = [...card.querySelectorAll('button')].find((x) => x.innerText.trim() === %%s); if (!b) return 'no button'; b.click(); return 'pressed ' + t(card.querySelector('.outc-foot')); }
  card.click(); return 'clicked ' + t(card.querySelector('.outc-foot')); })()""" % T
TAB = """(() => { const one = [...document.querySelectorAll('.review-tools .segment')].find((x) => x.innerText.trim().startsWith(%s)); if (!one) return 'no tab'; one.click(); return 'pressed'; })()"""
PANEL = "(() => { const n = document.getElementById('inspector'); return n && !n.hidden ? n.innerText.replace(/\\n+/g, ' | ').trim() : ''; })()"
VERSIONS = """(() => JSON.stringify(window.noir.store.artifactsOf(%s).slice().reverse().map((a, at) => ({ number: at + 1, id: a.id, state: a.state }))))()"""


def js(window, code):
    return window.evaluate_js(code)


def got(window, code):
    value = js(window, code)
    return json.loads(value) if isinstance(value, str) and value[:1] in "{[" else value


def wait_for(window, code, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if js(window, code):
            return True
        time.sleep(0.25)
    return False


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen; kept only
    when it is in the page's own colours."""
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
    user.GetWindowRect(handle, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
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
    own = sum(1 for dot in small.get_flattened_data() if dot in OWN) / (160 * 100)
    report["pictures"][f"round2_{name}.png"] = {"drawn by the window": bool(drawn), "share in the page's own colours": round(own, 2)}
    if drawn and own > 0.5:
        image.save(HERE / f"round2_{name}.png")


def step(window, what, did, pause=0.8):
    time.sleep(pause)
    seen = {"what": what, "did": did}
    review = got(window, REVIEW)
    seen["review"] = review
    report["steps"].append(seen)
    return review


def card(window, title, kind="", button=""):
    return js(window, CARD % (q(title), q(bool(kind)).lower(), q(kind), q(bool(button)).lower(), q(button)))


def play(window):
    try:
        wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
        js(window, CATCH)
        time.sleep(1.0)
        a, c, d = TASKS["A"], TASKS["C"], TASKS["D"]
        versions = got(window, VERSIONS % q(a["id"]))
        cut = next(one for one in versions if one["state"] == "incomplete")
        other = next(one for one in versions if one["state"] != "incomplete")
        report["task A's versions"] = versions
        go = lambda where: (js(window, f"window.noir.app.go({q(where)})"), time.sleep(0.8))  # noqa: E731

        # 1. the version asked for by its id, each time it is asked for
        go("operations")
        first = step(window, "Open on the incomplete run's card", card(window, a["title"], "incomplete", "Open"))
        picked = step(window, f"the tab of version {other['number']}", js(window, TAB % q(f"Version {other['number']}")))
        go("operations")
        again = step(window, "Open on the same card again", card(window, a["title"], "incomplete", "Open"))
        picture(window, "1_asked_for_again")
        step(window, f"the tab of version {other['number']} again", js(window, TAB % q(f"Version {other['number']}")))
        js(window, f"window.noir.app.review({q(a['id'])}, {q(cut['id'])})")
        stayed = step(window, "the same version asked for without leaving the page", "window.noir.app.review(task, version)")
        want = f"Version {cut['number']} of {len(versions)}"
        report["1. a version asked for by its id"] = {"first": first.get("meta"), "after the tab": picked.get("meta"), "asked for again": again.get("meta"), "asked for on the page": stayed.get("meta"),
                                                      "holds": first.get("meta") == want and picked.get("meta") != want and again.get("meta") == want and stayed.get("meta") == want}

        # 4. asked for with no version named, it opens on the version that waits, not the tab picked before
        picked = step(window, f"the tab of version {cut['number']}, the incomplete one", js(window, TAB % q(f"Version {cut['number']}")))
        go("home")
        js(window, f"window.noir.app.review({q(a['id'])})")
        waits = step(window, "the review asked for with no version named, from Home", "window.noir.app.review(task)")
        js(window, TAB % q(f"Version {cut['number']}"))
        time.sleep(0.5)
        js(window, f"window.noir.app.review({q(a['id'])})")
        there = step(window, "the same without leaving the page", "window.noir.app.review(task)")
        want = f"Version {other['number']} of {len(versions)}"
        report["4. no version named"] = {"picked before": picked.get("meta"), "from Home": waits.get("meta"), "on the page": there.get("meta"), "pill": waits.get("pill"),
                                         "holds": picked.get("meta") != want and waits.get("meta") == want and there.get("meta") == want}

        # 2. the panel of a run whose result was deleted
        go("operations")
        said = card(window, d["title"])
        time.sleep(0.8)
        panel = js(window, PANEL)
        picture(window, "2_result_deleted_panel")
        report["2. result deleted"] = {"card": said, "panel": panel, "holds": "Result deleted" in panel and "which was deleted afterwards" in panel and "ended without a result" not in panel and "Not reached" not in panel}

        # 3. the panel of a run that ended after its task was cancelled
        said = card(window, c["title"])
        time.sleep(0.8)
        panel = js(window, PANEL)
        picture(window, "3_after_cancel_panel")
        report["3. ended after cancel"] = {"card": said, "panel": panel, "holds": "It ended after the task was cancelled." in panel and "what happened" in panel.lower() and "what the engine said" not in panel.lower()}  # the page draws its small headings in capitals

        report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        window.destroy()


bridge = workspace.Bridge(SavedWorkspace(saved_path()))
passing = bridge._tell


def tell(event):
    told.append(event.get("type"))
    passing(event)


bridge._runtime = Runtime(tell)
x, y, width, height = workspace.open_size(workspace._work_area())
window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                               min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
bridge._window = window
window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)
webview.start(play, window)

report["events the engine told"] = told
(HERE / "real_window_round2.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({key: report[key] for key in report if key not in ("steps", "trace")}, indent=1, ensure_ascii=False))
print("written real_window_round2.json")
