"""R1, milestone 3, in the real window: the real window, bridge, engine and built-in model, on a
temporary data folder, the page's own buttons pressed by script and its boxes filled by script.

  A. A Writer task whose answer fills the model's room (a 139-line stock list, every line to be
     rewritten at length, as step 2's ledger play did on purpose): it must end Incomplete, its
     version kept and never offered for approval; then Try again with a note on the review page.
  B. A Writer task that finishes short, then Send back with a note that asks for every line at
     length: the send-back should run out of room, version 1 come back to review with the
     rewrite's note in Send back's box, a fresh start be refused, and Approve act on version 1.

Every event the engine tells is recorded as the bridge passes it, and checked against what the
window kept and what is on disk. Then the same folder is opened again in a new window.

    python real_window.py                        the runs
    python real_window.py <folder>               the same data folder opened again
    python real_window.py --snapshot <name>      a copy of workspace.json saved part-way (snap_a_incomplete.json: A
                                                 as it ran out of room; snap_b_sent_back.json: B with version 1 back in
                                                 review after its send-back ran out) opened in a new data folder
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
SNAPSHOT = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--snapshot" else ""
AGAIN = len(sys.argv) > 1
HOME = Path(sys.argv[1]) if AGAIN and not SNAPSHOT else Path(tempfile.mkdtemp(prefix="noir-r1-window-"))
os.environ["LOCALAPPDATA"] = str(HOME)
if SNAPSHOT:  # the saved file alone, in a data folder of its own, as the app finds it
    (HOME / "NoirAgents").mkdir(parents=True)
    shutil.copy(HERE / SNAPSHOT, HOME / "NoirAgents" / "workspace.json")
sys.path.insert(0, str(HERE.parents[2]))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import ImageGrab  # noqa: E402

from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

opened = []
webbrowser.open = lambda address: opened.append(["browser", address]) or True
os.startfile = lambda place: opened.append(["document", str(place)])
report = {"home": str(HOME), "looks": {}, "pressed": []}
PREFIX = f"{Path(SNAPSHOT).stem}_" if SNAPSHOT else "again_" if AGAIN else ""
RECORD = (HERE / "engine-events.json") if SNAPSHOT else HOME / "engine-events.json"  # every event the engine told in the runs
FIRST = HERE / "real_window.json"
told = []

# About 2,400 tokens of a numbered list: a rewrite of every line at length can't fit in the 4,096 the model holds.
STOCK = "\n".join(f"{n}. Shelf {n} holds {n * 3} boxes of item code AX-{n:04d}, checked on day {n % 28 + 1}." for n in range(1, 140))
LONG_TASK = "Rewrite every line of this stock list as a full paragraph of three sentences, each line its own paragraph, in order, leaving none out."
SHORT_TASK = "How many shelves in this stock list hold more than 400 boxes? Answer in one sentence."
RETRY_NOTE = "Only list the numbers of the shelves that hold more than 400 boxes, on one line."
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


def picture(window, name):
    try:
        rect = wintypes.RECT()
        ctypes.windll.dwmapi.DwmGetWindowAttribute(window.native.Handle.ToInt32(), 9, ctypes.byref(rect), ctypes.sizeof(rect))
        ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True).save(HERE / f"{PREFIX}{name}.png")
    except Exception as error:
        report.setdefault("pictures", []).append(repr(error))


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
        # A: the answer fills the room.
        a = js(window, MAKE % (q(STOCK), q(LONG_TASK)))
        report["tasks"] = {"A": {"id": a, "title": LONG_TASK}}
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.8)
        report["A start"] = js(window, READY % q(LONG_TASK))
        report["A run"] = run_until_ended(window, a)
        look(window, "A ran out of room", a, LONG_TASK, "a1_incomplete")
        shutil.copy(saved_path(), HERE / "snap_a_incomplete.json")
        # Try again with a note, from the review page's own bar and box.
        js(window, f"window.noir.app.review({q(a)})")
        time.sleep(0.8)
        press(window, ".review-bar", "Try again with a note", "A: open the note box")
        report["A note box"] = got(window, REVIEW % T)
        js(window, TYPE % (q(".review-note input"), q(RETRY_NOTE)))
        picture(window, "a2_try_again_with_a_note")
        press(window, ".review-note", "Try again", "A: try again with the note")
        report["A retry run"] = run_until_ended(window, a)
        look(window, "A tried again with a note", a, LONG_TASK, "a3_tried_again")
        # B: a short answer, then a send-back that asks for every line at length.
        b = js(window, MAKE % (q(STOCK), q(SHORT_TASK)))
        report["tasks"]["B"] = {"id": b, "title": SHORT_TASK}
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.8)
        report["B start"] = js(window, READY % q(SHORT_TASK))
        report["B run"] = run_until_ended(window, b)
        look(window, "B finished", b, SHORT_TASK, "b1_finished")
        for attempt in (1, 2):
            js(window, f"window.noir.app.review({q(b)})")
            time.sleep(0.8)
            press(window, ".review-bar", "Send back", f"B: open Send back's box ({attempt})")
            report[f"B send-back box {attempt}"] = got(window, REVIEW % T)
            js(window, TYPE % (q(".review-note input"), q(SEND_NOTE)))
            press(window, ".review-note", "Send back", f"B: send back ({attempt})")
            report[f"B send-back run {attempt}"] = run_until_ended(window, b)
            seen = look(window, f"B after send-back {attempt}", b, SHORT_TASK, f"b2_sent_back_{attempt}")
            if seen["store"]["runs"][-1]["state"] == "incomplete":
                shutil.copy(saved_path(), HERE / "snap_b_sent_back.json")
                break
        # With version 1 back in review: Send back's box holds the rewrite's note, and a fresh start is refused.
        js(window, f"window.noir.app.review({q(b)})")
        time.sleep(0.8)
        press(window, ".review-bar", "Send back", "B: Send back's box after the rewrite ran out")
        report["B box after"] = got(window, REVIEW % T)
        picture(window, "b3_send_back_box_after")
        press(window, ".review-bar", "Send back", "B: close the box")
        report["B fresh start"] = got(window, f"JSON.stringify(window.noir.store.canStart({q(b)}))")
        press(window, ".review-bar", "Approve", "B: approve the version in review")
        time.sleep(1.2)
        look(window, "B approved", b, SHORT_TASK, "b4_approved")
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
    if SNAPSHOT and not run:
        continue  # a run made after the snapshot was taken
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
name = f"real_window_{Path(SNAPSHOT).stem}.json" if SNAPSHOT else "real_window_again.json" if AGAIN else "real_window.json"
(HERE / name).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({key: report[key] for key in report if key not in ("looks", "trace")}, indent=1, ensure_ascii=False))
print("written", name)
