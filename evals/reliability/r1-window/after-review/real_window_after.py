"""R1, milestone 3, in the real window again, after the review's fixes (17 December 2026): the real
window, bridge, engine and built-in model, on a temporary data folder, the page's own buttons pressed
and its boxes filled by script. Where a button sits behind a confirm (Cancel, Delete, Remove) the
store's own function is called, as the button does after its yes, and the report says so.

  A. A Writer task whose answer fills the model's room: Incomplete. On the review page, with the note
     box open there is one Try again; pressed with nothing written it starts nothing; with a note it
     starts again.
  B. A Writer task that finishes short. Sent back with a note that can't fit: the rewrite runs out of
     room and version 1 is back on the page. Sent back again with a short note, without leaving the
     page: when the rewrite is over the page shows the new version by itself, with Approve. Sent back
     a third time and Writer removed from the Space while it runs: the page says nobody is assigned,
     Send back is off, and Approve works.
  C. A long task cancelled while it runs: its card says how it ended and names no stage.
  D. A short task whose result is deleted before it is decided on: its run is never said to be approved.
  Then every finished card's foot is measured in the page, at the window's own width and a narrow one.

    python real_window_after.py              the plays
    python real_window_after.py <folder>     the same data folder opened again
"""
import ctypes
import json
import os
import shutil
import sys
import tempfile
import time
import webbrowser
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = ""
AGAIN = len(sys.argv) > 1
HOME = Path(sys.argv[1]) if AGAIN and not SNAPSHOT else Path(tempfile.mkdtemp(prefix="noir-r1-window-"))
os.environ["LOCALAPPDATA"] = str(HOME)
if SNAPSHOT:  # the saved file alone, in a data folder of its own, as the app finds it
    (HOME / "NoirAgents").mkdir(parents=True)
    shutil.copy(HERE / SNAPSHOT, HOME / "NoirAgents" / "workspace.json")
sys.path.insert(0, str(HERE.parents[3]))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

opened = []
webbrowser.open = lambda address: opened.append(["browser", address]) or True
os.startfile = lambda place: opened.append(["document", str(place)])
report = {"home": str(HOME), "looks": {}, "pressed": []}
PREFIX = f"{Path(SNAPSHOT).stem}_" if SNAPSHOT else "again_" if AGAIN else ""
RECORD = (HERE / "engine-events.json") if SNAPSHOT else HOME / "engine-events.json"  # every event the engine told in the runs
FIRST = HERE / "real_window_after.json"
told = []
OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)

# About 2,400 tokens of a numbered list: a rewrite of every line at length can't fit in the 4,096 the model holds.
STOCK = "\n".join(f"{n}. Shelf {n} holds {n * 3} boxes of item code AX-{n:04d}, checked on day {n % 28 + 1}." for n in range(1, 140))
LONG_TASK = "Rewrite every line of this stock list as a full paragraph of three sentences, each line its own paragraph, in order, leaving none out."
SHORT_TASK = "How many shelves in this stock list hold more than 400 boxes? Answer in one sentence."
RETRY_NOTE = "Only list the numbers of the shelves that hold more than 400 boxes, on one line."
SHORT_NOTE = "Give only the number, with nothing else."
CANCEL_TASK = "Rewrite every line of this stock list as two full sentences, each line its own paragraph, in order."
DELETE_TASK = "How many shelves in this stock list hold fewer than 30 boxes? Answer in one sentence."
SEND_NOTE = ("Now rewrite every line of the stock list as a full paragraph of three sentences, each line its own paragraph, "
             "in order, leaving none out.")

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message)));"
MAKE = """(() => { const S = window.noir.store, home = window.noir.starter.home(), writer = window.noir.starter.agentOf('writer');
  let note = S.all('resources').find((r) => r.name === 'Stock list');
  if (!note) { note = S.createResource({ space: home.id, name: 'Stock list', kind: 'note', where: %s }); S.grant(note.id, writer.id); }
  const t = S.createTask({ space: home.id, title: %s }); S.assign(t.id, writer.id); S.attach(note.id, t.id); return t.id; })()"""
STATE = """(() => { const S = window.noir.store, R = window.noir.reading, t = S.task(%s); if (!t) return JSON.stringify({ gone: true });
  const vs = S.artifactsOf(t.id).slice().reverse(), rs = S.runsOf(t.id).slice().reverse(), n = (id) => vs.findIndex((a) => a.id === id) + 1;
  return JSON.stringify({ status: t.status, said: S.taskState(t), inReview: S.inReview(t.id) ? n(S.inReview(t.id).id) : 0, rewrite: S.rewriteOf(t.id) ? S.rewriteOf(t.id).state : '',
    versions: vs.map((a) => ({ number: n(a.id), state: a.state, word: R.word(a).words, why: a.why || '', cut_off: a.cut_off || null, answer: typeof a.answer === 'string' ? a.answer.length : null,
      text: a.text.length, from: a.from ? n(a.from) : 0, note: a.note })),
    runs: rs.map((r) => ({ state: r.state, ended: Boolean(r.ended), why: r.why || '', cut_off: r.cut_off || null, error: r.error || '', note: r.note, sentBack: r.sentBack ? n(r.sentBack) : 0,
      coverage: r.coverage ? Object.keys(r.coverage).sort() : null, text: r.text.length, raw: r.raw ? r.raw.length : 0 })),
    canStart: S.canStart(t.id), attention: S.attention().filter((a) => a.id === t.id).map((a) => a.kind + ': ' + a.why) }); })()"""
OPS = """(() => { const t = %s, title = %s;
  return JSON.stringify({ columns: [...document.querySelectorAll('.col')].filter((c) => t(c.querySelector('.col-task')) === title).map((c) => ({ state: t(c.querySelector('.col-state')),
      nodes: [...c.querySelectorAll('.node')].map((n) => n.className.replace('node ', '') + ': ' + t(n)), buttons: [...c.querySelectorAll('button')].map((b) => t(b)).filter(Boolean) })),
    cards: [...document.querySelectorAll('.outc')].filter((c) => t(c.querySelector('.outc-title')) === title).map((c) => ({ kind: c.className, text: t(c.querySelector('.outc-text')).slice(0, 160),
      foot: t(c.querySelector('.outc-foot')), buttons: [...c.querySelectorAll('button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')) })),
    writer: [...document.querySelectorAll('.side-agent')].map(t).filter((s) => s.startsWith('Writer')) }); })()"""
BLOCK = """(() => { const t = %s, b = document.querySelector('#content [data-type="task"][data-id="' + %s + '"]'); if (!b) return JSON.stringify({ none: true });
  return JSON.stringify({ pill: t(b.querySelector('.status')), text: t(b).slice(0, 300), buttons: [...b.querySelectorAll('button')].map((x) => t(x) + (x.disabled ? ' (off)' : '')).filter(Boolean) }); })()"""
REVIEW = """(() => { const t = %s, bar = document.querySelector('.review-bar'); if (!bar) return JSON.stringify({ none: t(document.getElementById('content')).slice(0, 200) });
  return JSON.stringify({ pill: t(bar.querySelector('.status')), meta: t(bar.querySelector('.review-by .block-meta')), why: t(bar.querySelector('.review-why')),
    buttons: [...bar.querySelectorAll('button')].map((x) => t(x) + (x.disabled ? ' (off)' : '')).filter(Boolean), box: (bar.querySelector('.review-note input') || {}).value || '',
    boxSays: t(bar.querySelector('.review-note .part-quiet')), banners: [...document.querySelectorAll('.review-main .banner')].map(t), tabs: [...document.querySelectorAll('.review-tools .segment')].map((x) => t(x) + (x.getAttribute('aria-pressed') === 'true' ? ' (shown)' : '')),
    raw: Boolean(document.querySelector('.raw-reply')), side: t(document.querySelector('.review-side')).slice(0, 300), result: t(document.querySelector('.review-main .result')).slice(0, 200) }); })()"""
HOME_ROWS = """(() => { const t = %s; return JSON.stringify([...document.querySelectorAll('#content .row')].map(t).filter((s) => s.includes(%s))); })()"""
PRESS = """(() => { const root = document.querySelector(%s); if (!root) return 'no place';
  const all = [...root.querySelectorAll('button')]; const one = all.find((b) => b.innerText.trim() === %s);
  if (!one || one.disabled) return 'no: ' + all.map((b) => b.innerText.trim() + (b.disabled ? ' (off)' : '')).filter(Boolean).join(' | '); one.click(); return 'pressed'; })()"""
TYPE = """(() => { const n = document.querySelector(%s); if (!n) return 'no box'; n.value = %s; n.dispatchEvent(new Event('input', { bubbles: true })); return 'typed'; })()"""
READY = """(() => { const row = [...document.querySelectorAll('.row.ready')].find((r) => r.querySelector('.row-words').innerText.trim() === %s); if (!row) return 'no row';
  const b = row.querySelector('button'); if (!b || b.disabled) return 'off: ' + row.innerText.replace(/\\n+/g, ' | '); b.click(); return 'pressed'; })()"""
FEET = """(() => JSON.stringify([...document.querySelectorAll('.outc')].map((c) => { const f = c.querySelector('.outc-foot'), w = f.querySelector('span'), a = f.querySelector('.row-actions'), r = c.getBoundingClientRect();
  return { card: Math.round(r.width), words: w.innerText, shown: w.clientWidth, needs: w.scrollWidth, actions: a ? a.tagName : '',
    buttons: [...f.querySelectorAll('button')].map((b) => { const x = b.getBoundingClientRect(); return { label: b.innerText.trim(), whole: x.left >= r.left - 0.5 && x.right <= r.right + 0.5 && x.width > 20, width: Math.round(x.width) }; }) }; })))()"""
SEND_BACK = """(() => { const b = [...document.querySelectorAll('.review-bar .review-top button')].find((x) => x.innerText.trim() === 'Send back'); return JSON.stringify(b ? { off: b.disabled, title: b.title } : { none: true }); })()"""
TOASTS = "(() => { const n = document.getElementById('toast'); return JSON.stringify(n && !n.hidden ? [n.innerText.trim()] : []); })()"
ENDED = "(() => { const r = window.noir.store.runsOf(%s)[0]; return r && r.ended ? 'yes' : ''; })()"
GOING = "(() => { const r = window.noir.store.runsOf(%s)[0]; return r && !r.ended ? 'yes' : ''; })()"
q = json.dumps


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
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen: the first
    play of 17 December took the screen where the window stood, and another program was in front of it the whole time."""
    try:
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
        report.setdefault("pictures", {})[f"{PREFIX}{name}.png"] = {"drawn by the window": bool(drawn), "share in the page's own colours": round(own, 2)}
        if drawn and own > 0.5:  # a picture that is not the page's own is not kept
            image.save(HERE / f"{PREFIX}{name}.png")
    except Exception as error:
        report.setdefault("picture errors", []).append(repr(error))


def press(window, root, label, why):
    said = js(window, PRESS % (q(root), q(label)))
    report["pressed"].append({"why": why, "where": root, "label": label, "said": said})
    time.sleep(0.4)
    return said


def look(window, name, task, title, shoot=""):
    """Where the task stands in the store, and what Operations, its block, its review page and Home show."""
    seen = {"store": got(window, STATE % q(task))}
    home = js(window, "window.noir.starter.home().id")
    js(window, "window.noir.app.go('operations')")
    time.sleep(0.8)
    seen["operations"] = got(window, OPS % (T, q(title)))
    if shoot:
        picture(window, f"{shoot}_operations")
    js(window, f"window.noir.app.go('space/' + {q(home)})")
    time.sleep(0.8)
    seen["block"] = got(window, BLOCK % (T, q(task)))
    js(window, f"window.noir.app.review({q(task)})")
    time.sleep(0.8)
    seen["review"] = got(window, REVIEW % T)
    if shoot:
        picture(window, f"{shoot}_review")
    js(window, "window.noir.app.go('home')")
    time.sleep(0.8)
    seen["home"] = got(window, HOME_ROWS % (T, q(title[:40])))
    report["looks"][name] = seen
    return seen


def run_until_ended(window, task, seconds=420):
    began = time.time()
    wait_for(window, GOING % q(task), 20)
    ended = wait_for(window, ENDED % q(task), seconds)
    time.sleep(1.2)  # the store writes a quarter of a second after the last change
    return {"ended": ended, "seconds": round(time.time() - began, 1)}


def first(window):
    try:
        wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
        js(window, CATCH)
        home = js(window, "window.noir.starter.home().id")
        writer = js(window, "window.noir.starter.agentOf('writer').id")
        # A: the answer fills the room; then the note box.
        a = js(window, MAKE % (q(STOCK), q(LONG_TASK)))
        report["tasks"] = {"A": {"id": a, "title": LONG_TASK}}
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.8)
        report["A start"] = js(window, READY % q(LONG_TASK))
        report["A run"] = run_until_ended(window, a)
        look(window, "A ran out of room", a, LONG_TASK, "a1_incomplete")
        js(window, f"window.noir.app.review({q(a)})")
        time.sleep(0.8)
        report["A bar, box shut"] = got(window, REVIEW % T)["buttons"]
        press(window, ".review-bar", "Try again with a note", "A: open the note box")
        report["A bar, box open"] = got(window, REVIEW % T)["buttons"]
        picture(window, "a2_note_box_open")
        press(window, ".review-note", "Try again", "A: the one Try again, with nothing written")
        time.sleep(0.6)
        report["A nothing written"] = {"toasts": got(window, TOASTS), "store": got(window, STATE % q(a))["status"], "going": js(window, GOING % q(a)) or "no"}
        js(window, TYPE % (q(".review-note input"), q(RETRY_NOTE)))
        press(window, ".review-note", "Try again", "A: try again with the note")
        report["A retry run"] = run_until_ended(window, a)
        look(window, "A tried again with a note", a, LONG_TASK, "a3_tried_again")
        # B: finished, then sent back three times without leaving the review page.
        b = js(window, MAKE % (q(STOCK), q(SHORT_TASK)))
        report["tasks"]["B"] = {"id": b, "title": SHORT_TASK}
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.8)
        report["B start"] = js(window, READY % q(SHORT_TASK))
        report["B run"] = run_until_ended(window, b)
        look(window, "B finished", b, SHORT_TASK, "b1_finished")
        js(window, f"window.noir.app.review({q(b)})")
        time.sleep(0.8)
        for attempt in (1, 2):  # a rewrite that can't fit
            press(window, ".review-bar .review-top", "Send back", f"B: open Send back's box ({attempt})")
            js(window, TYPE % (q(".review-note input"), q(SEND_NOTE)))
            press(window, ".review-note", "Send back", f"B: send back, too long to fit ({attempt})")
            time.sleep(1.0)
            report[f"B page while it is rewritten {attempt}"] = got(window, REVIEW % T)
            report[f"B long send-back {attempt}"] = run_until_ended(window, b)
            report[f"B page after the long send-back {attempt}"] = got(window, REVIEW % T)  # not navigated to: the page as it is
            if got(window, STATE % q(b))["runs"][-1]["state"] == "incomplete":
                break
        picture(window, "b2_rewrite_ran_out_review")
        press(window, ".review-bar .review-top", "Send back", "B: open Send back's box again")
        report["B box after the rewrite ran out"] = got(window, REVIEW % T)["box"]
        js(window, TYPE % (q(".review-note input"), q(SHORT_NOTE)))
        press(window, ".review-note", "Send back", "B: send back, short")
        time.sleep(1.0)
        report["B page while it is rewritten, short"] = got(window, REVIEW % T)
        report["B short send-back"] = run_until_ended(window, b)
        report["B page after the short send-back"] = got(window, REVIEW % T)  # not navigated to: it should show the new version
        picture(window, "b3_new_version_shown_review")
        look(window, "B new version in review", b, SHORT_TASK, "b3_new_version")
        # Sent back once more, and Writer removed from the Space while it runs (the store's own call, as Remove does after its yes).
        js(window, f"window.noir.app.review({q(b)})")
        time.sleep(0.8)
        press(window, ".review-bar .review-top", "Send back", "B: open Send back's box, third time")
        js(window, TYPE % (q(".review-note input"), q(SEND_NOTE)))
        press(window, ".review-note", "Send back", "B: send back, then remove Writer")
        wait_for(window, GOING % q(b), 20)
        time.sleep(1.5)
        js(window, f"window.noir.store.removeFromSpace({q(writer)}, {q(home)})")
        time.sleep(2.0)
        report["B page with nobody assigned"] = got(window, REVIEW % T)
        report["B Send back with nobody assigned"] = got(window, SEND_BACK)
        js(window, f"window.noir.store.sendBack({q(b)}, 'Again.').then((a) => {{ window.__sent = JSON.stringify(a); }})")
        time.sleep(0.6)
        report["B store's Send back with nobody assigned"] = got(window, "window.__sent || ''")
        picture(window, "b4_nobody_assigned_review")
        look(window, "B nobody assigned", b, SHORT_TASK, "b4_nobody_assigned")
        js(window, f"window.noir.app.review({q(b)})")
        time.sleep(0.8)
        press(window, ".review-bar", "Approve", "B: approve the version in review")
        time.sleep(1.2)
        look(window, "B approved", b, SHORT_TASK, "b5_approved")
        # Writer back in the Space, with what it may use, for C and D.
        js(window, f"(() => {{ const S = window.noir.store; S.addToSpace({q(writer)}, {q(home)}); const n = S.all('resources').find((r) => r.name === 'Stock list'); S.grant(n.id, {q(writer)}); }})()")
        # C: cancelled while it runs (the store's own call, as Cancel does after its yes).
        c = js(window, MAKE % (q(STOCK), q(CANCEL_TASK)))
        report["tasks"]["C"] = {"id": c, "title": CANCEL_TASK}
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.8)
        report["C start"] = js(window, READY % q(CANCEL_TASK))
        wait_for(window, GOING % q(c), 20)
        time.sleep(4.0)
        js(window, f"window.noir.store.cancelTask({q(c)})")
        report["C run"] = run_until_ended(window, c, 120)
        look(window, "C cancelled while it ran", c, CANCEL_TASK, "c1_cancelled")
        # D: its result deleted before it is decided on (the store's own call, as Delete does after its yes).
        d = js(window, MAKE % (q(STOCK), q(DELETE_TASK)))
        report["tasks"]["D"] = {"id": d, "title": DELETE_TASK}
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.8)
        report["D start"] = js(window, READY % q(DELETE_TASK))
        report["D run"] = run_until_ended(window, d)
        js(window, f"window.noir.store.deleteArtifact(window.noir.store.inReview({q(d)}).id)")
        time.sleep(1.0)
        look(window, "D result deleted", d, DELETE_TASK, "d1_result_deleted")
        # Every finished card's foot, measured in the page: at this width, and with the window narrow.
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.8)
        report["feet"] = {"at the window's own width": got(window, FEET)}
        window.resize(1000, 760)
        time.sleep(1.5)
        report["feet"]["window 1000 wide"] = got(window, FEET)
        picture(window, "e1_operations_1000_wide")
        window.resize(720, 640)
        time.sleep(1.5)
        report["feet"]["window 720 wide"] = got(window, FEET)
        picture(window, "e2_operations_720_wide")
        report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        window.destroy()


def again(window):
    try:
        wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
        js(window, CATCH)
        time.sleep(1.0)
        report["tasks"] = json.loads(FIRST.read_text(encoding="utf-8"))["tasks"]
        for key, one in report["tasks"].items():
            if js(window, f"window.noir.store.task({q(one['id'])}) ? 'yes' : ''"):  # a snapshot may be from before the task was made
                look(window, f"{key} opened again", one["id"], one["title"], f"{key.lower()}")
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.8)
        report["feet"] = {"at the window's own width": got(window, FEET)}
        picture(window, "e0_operations")
        js(window, "document.querySelector('.outc').scrollIntoView({ block: 'center' })")  # the finished cards, with their feet
        time.sleep(0.8)
        picture(window, "e0_operations_finished")
        window.resize(1000, 760)
        time.sleep(1.5)
        report["feet"]["window 1000 wide"] = got(window, FEET)
        picture(window, "e1_operations_1000_wide")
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
    told.append(json.loads(json.dumps(event)))  # exactly what goes to the page, as the bridge sends it
    passing(event)


bridge._runtime = Runtime(tell)
x, y, width, height = workspace.open_size(workspace._work_area())
window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                               min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
bridge._window = window
window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)
webview.start(again if AGAIN else first, window)

if not AGAIN:
    RECORD.write_text(json.dumps(told, ensure_ascii=False), encoding="utf-8")
    shutil.copy(RECORD, HERE / "engine-events.json")
sent = json.loads(RECORD.read_text(encoding="utf-8"))
disk = json.loads(saved_path().read_text(encoding="utf-8"))
check = []
for event in sent:
    if event["type"] not in ("Finished", "Incomplete", "Failed", "Stopped"):
        continue
    run = next((one for one in disk["executions"] if one["id"] == event["run"]), None)
    version = next((one for one in disk["artifacts"] if one["run"] == event["run"]), None)
    if not run:
        continue  # a run whose record went with something deleted
    row = {"run": event["run"], "end": event["type"], "run on disk": run and run["state"], "version on disk": version and version["state"]}
    if event["type"] == "Incomplete":
        row.update({
            "why kept": bool(run) and run.get("why") == event["why"] and bool(version) and version.get("why") == event["why"],
            "cut_off kept": bool(run) and run.get("cut_off") == event["cut_off"] and bool(version) and version.get("cut_off") == event["cut_off"],
            "cut_off": event["cut_off"],
            "partial answer kept": bool(version) and version.get("answer") == event["answer"] and version.get("text") == event["text"],
            "words kept": len(event["answer"]),
            "coverage kept": bool(run) and json.dumps(run.get("coverage"), sort_keys=True) == json.dumps(event["coverage"], sort_keys=True),
        })
    check.append(row)
report["events the engine told"] = {kind: sum(1 for event in sent if event["type"] == kind) for kind in sorted({event["type"] for event in sent})}
report["ends checked against disk"] = check
report["opened"] = opened
name = "real_window_after_again.json" if AGAIN else "real_window_after.json"
(HERE / name).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({key: report[key] for key in report if key not in ("looks", "trace")}, indent=1, ensure_ascii=False))
print("written", name)
