"""The draft job in the real window (22 December 2026): a first draft of an assignment, from start to end.

The real window, the real bridge, the real engine, and the real Claude plan through Anthropic's own app
(Claude Code), on a temporary data folder. Everything the plan is sent is made up: the problem set and
the lecture the two plans were measured on (evals/school/plan-compare, evals/school/step-3), and one
sentence written here. Nothing of anyone's own is read or sent. No sign-in is opened, typed or seen:
the play only reads whether the company's app says it is signed in.

The course site is a made-up calendar link on 127.0.0.1. The play's own password store is memory. The
plan is switched on, and the Writer set to it, with the page's own buttons, in the play's own temporary
data folder: nobody's real Noir is touched. Windows' folder dialog is answered by the play, and Open is
written down, not opened: no browser is started.

    python real_window.py            # plays both windows, one after the other, and writes real_window.json

The page's own buttons are pressed and its own boxes filled by script; no real mouse or keys. The
pictures are the window's own (PrintWindow), never a piece of the screen. The record and pictures are
put here only when both windows played to the end with every check holding. It asks the plan for two
answers (the draft, and the draft again with a change).
"""
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")
FEED = "/feeds/calendars/user_madeUpForTheDraftPlay7731.ics"  # the link is a secret: whoever holds it reads the calendar
PARTS = ("first", "again")
COURSE = "CIVE 310"
THING = "Problem set 5"
ASKS = (REPO / "evals/school/plan-compare/material/problem-set-5.txt").read_text(encoding="utf-8")
LECTURE = (REPO / "evals/school/step-3/lecture.txt").read_text(encoding="utf-8")
SHEET = json.loads((REPO / "evals/school/plan-compare/criteria.json").read_text(encoding="utf-8"))["A"]
OLD_LECTURE = ("Lecture 4. Pipe networks. Made up for a play of the app. A network is solved for the flow in each pipe and the head at each node. "
               "Head loss in a pipe rises with the square of the flow, more or less, and falls steeply as the pipe gets wider. Loops are balanced until "
               "the head losses around each one sum to nothing. That is all for today.")
SYLLABUS = "CIVE 310 Urban Water Systems. Made up for a play of the app. Lectures on Mondays and Wednesdays. Problem sets are handed in as one PDF."
MINE = ("A pressure zone needs three kinds of storage. Equalising storage evens out the day: it fills at night and empties at the peak. "
        "Fire storage is the water held back for fighting a fire. Emergency storage keeps the zone supplied when a pump or a main is out.")
CHANGE = "Make the answer to question 3 shorter: two sentences at most."

if len(sys.argv) < 4:
    # ------------------------------------------------------------ the parent: the made-up course, then the two windows
    import socket

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    home = tempfile.mkdtemp(prefix="noir-draft-job-")
    made = Path(tempfile.mkdtemp(prefix="noir-draft-job-made-"))
    course = Path(tempfile.mkdtemp(prefix="noir-draft-job-course-")) / COURSE
    course.mkdir()
    NOW = datetime.now().astimezone()

    def day(days):
        return (NOW + timedelta(days=days)).date().isoformat()

    # Three files in the course's folder: a lecture from within the assignment's dates, one from long before, and one with no date.
    (course / f"{day(-5)} Lecture 9 Storage for a pressure zone.txt").write_text(LECTURE, encoding="utf-8")
    (course / f"{day(-30)} Lecture 4 Pipe networks.txt").write_text(OLD_LECTURE, encoding="utf-8")
    (course / "Syllabus.txt").write_text(SYLLABUS, encoding="utf-8")

    def on(days, hour=23, minute=59):
        at = (NOW + timedelta(days=days)).date()
        return f"DTSTART:{datetime(at.year, at.month, at.day, hour, minute).astimezone().astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"

    def event(uid, title, when):
        return f"BEGIN:VEVENT\r\nUID:{uid}\r\n{when}\r\nSUMMARY:{title} [{COURSE}]\r\nEND:VEVENT\r\n"

    CALENDAR = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//made up for the play//EN\r\n"
                + event("event-assignment-4", "Problem set 4", on(-8))  # the one before it of its kind: course files are taken from that day on
                + event("event-assignment-5", THING, on(3))
                + event("event-calendar-event-9", "Midterm 2", on(6, 10, 0))  # an exam: no draft is offered for one
                + "END:VCALENDAR\r\n")
    asked = []

    class StandIn(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _answer(self, method):
            asked.append({"method": method, "path": self.path})
            found = method == "GET" and self.path == FEED
            body = CALENDAR.encode("utf-8") if found else b"not here"
            self.send_response(200 if found else 404)
            self.send_header("Content-Type", "text/calendar; charset=utf-8" if found else "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._answer("GET")

        def do_POST(self):
            self._answer("POST")

    server = ThreadingHTTPServer(("127.0.0.1", port), StandIn)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    report = {"home": home, "the stand-in": f"http://127.0.0.1:{port}", "the course's folder": sorted(file.name for file in course.iterdir())}
    for part in PARTS:
        done = subprocess.run([sys.executable, __file__, part, home, str(port), str(made), str(course)], capture_output=True, text=True, encoding="utf-8", timeout=1500)
        found = made / f"real_window_{part}.json"
        report[part] = json.loads(found.read_text(encoding="utf-8")) if found.exists() else {"error": done.stderr[-3000:]}
        if found.exists():
            found.unlink()
        if done.returncode or report[part].get("error") or not report[part].get("every check holds"):
            report[part]["stderr"] = done.stderr[-3000:]
            break
    server.shutdown()
    report["asked of the stand-in"] = {"requests": len(asked), "every one a GET of the calendar": all(one == {"method": "GET", "path": FEED} for one in asked)}
    (made / "keys.json").unlink(missing_ok=True)  # the play's own password store, between its two windows: only the made-up link was in it
    whole = all(report.get(part, {}).get("every check holds") and all(one.get("kept") for one in report[part].get("pictures", {}).values()) for part in PARTS)
    if whole:  # only a play that went to its end takes the place of what is here
        for file in sorted([*made.glob("*.png"), *made.glob("*.md")]):
            shutil.copyfile(file, HERE / file.name)
        (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    (made / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")  # this play's own, whole or not, beside what it made
    for part in PARTS:
        told = report.get(part, {})
        print(part, {name: one.get("holds") for name, one in told.get("checks", {}).items()}, {name: one.get("kept") for name, one in told.get("pictures", {}).items()},
              told.get("error", ""), (told.get("trace") or told.get("stderr") or "")[-2500:])
    print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {made}")
    sys.exit(0 if whole else 1)

# ---------------------------------------------------------------- one window, in a program of its own

PART, HOME, PORT, MADE, FOLDER = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]), sys.argv[5]
os.environ["LOCALAPPDATA"] = str(HOME)

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge import drafting, plans  # noqa: E402
from concierge.accounts import CLAUDE_CODE  # noqa: E402
from concierge.connections import Connections, MemoryKeys, connections_path  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

BASE = f"http://127.0.0.1:{PORT}"
OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours, as earlier plays held them; this look's are read from the page below
report = {"part": PART, "steps": [], "pictures": {}, "checks": {}}
q = json.dumps
closed = threading.Event()
opened = []

# ------------------------------------------------------------ reading and pressing the page

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = ("window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message) + ' @ ' + (e.filename || '').split('/').pop() + ':' + e.lineno));"
         "window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason)));")
DETAIL = """(() => { const t = %s, d = document.querySelector('.cw-detail'); if (!d) return JSON.stringify(null);
  return JSON.stringify({ title: t(d.querySelector('h2')), heads: [...d.querySelectorAll('.cw-head')].map((h) => h.textContent.trim()), ver: t(d.querySelector('.cw-ver')), note: t(d.querySelector('.cw-note')),
    parts: [...d.querySelectorAll('.cw-part')].map((p) => ({ name: p.querySelector('.cw-part-name').textContent.trim(), tag: t(p.querySelector('.cw-sure')), look: p.classList.contains('look'),
      text: p.querySelector('.prose') ? p.querySelector('.prose').innerText.trim() : '', cite: [...p.querySelectorAll('.cw-cite')].map(t), need: [...p.querySelectorAll('.cw-need')].map(t),
      flags: [...p.querySelectorAll('.cw-flag')].map(t) })),
    loose: [...d.querySelectorAll('.cw-loose .cw-flag')].map(t), quiet: [...d.querySelectorAll('p.part-quiet')].map(t), bad: [...d.querySelectorAll('p.part-quiet.bad')].map(t),
    buttons: [...d.querySelectorAll('button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')) }); })()""" % T
DIALOG = """(() => { const t = %s, pane = document.querySelector('#layer .dialog'); if (!pane) return JSON.stringify(null);
  return JSON.stringify({ title: t(pane.querySelector('h2')), text: pane.innerText.replace(/\\n+/g, ' | '), buttons: [...pane.querySelectorAll('button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')) }); })()""" % T
CARDS = """(() => { const t = %s; return JSON.stringify([...document.querySelectorAll('.conn')].map((card) => ({ name: t(card.querySelector('h2')), status: t(card.querySelector('.status')),
  buttons: [...card.querySelectorAll('button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')) }))); })()""" % T
IN_CARD = """(() => { const card = [...document.querySelectorAll('.conn')].find((c) => c.querySelector('h2').innerText.trim() === %s); if (!card) return 'no such card';
  const one = [...card.querySelectorAll('button')].find((x) => x.innerText.trim() === %s); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""
RUNS_ON = """(() => { const t = %s, pane = document.querySelector('#layer .dialog'); if (!pane) return JSON.stringify(null);
  const field = [...pane.querySelectorAll('.field')].find((f) => f.querySelector('.field-label') && f.querySelector('.field-label').innerText.trim() === 'Runs on');
  if (!field) return JSON.stringify({ title: t(pane.querySelector('h2')), field: false });
  return JSON.stringify({ title: t(pane.querySelector('h2')), options: [...field.querySelectorAll('.choice')].map((c) => ({ label: t(c.querySelector('b')), about: t(c.querySelector('span')),
    chosen: c.getAttribute('aria-pressed') === 'true' })), says: t(field.querySelector('.runs-on .field-hint')) }); })()""" % T
CHOOSE_MODEL = """(() => { const pane = document.querySelector('#layer .dialog'); const field = [...pane.querySelectorAll('.field')].find((f) => f.querySelector('.field-label') && f.querySelector('.field-label').innerText.trim() === 'Runs on');
  const one = [...field.querySelectorAll('.choice')].find((c) => c.querySelector('b').innerText.includes(%s)); if (!one) return 'no such choice'; one.click(); return 'chosen'; })()"""
TASK = "(() => { const s = window.noir.store, one = s.all('tasks').find((t) => t.draft && t.title === %s); return JSON.stringify(one ? { id: one.id, status: one.status, draft: one.draft, about: one.about, brief: one.brief } : null); })()"
RUN = """(() => { const s = window.noir.store, run = s.runsOf(%s)[%d]; if (!run) return JSON.stringify(null);
  return JSON.stringify({ state: run.state, way: run.way || '', model: run.model || '', plan: run.plan || null, seconds: run.seconds || 0, cause: run.cause || '', error: run.error || '', said: run.said || '',
    stages: (run.stages || []).map((one) => [one.key, one.label, one.by || '']), steps: (run.steps || []).map((step) => step.text),
    ledger: ((run.coverage || {}).sources || []).map((one) => [one.name, one.read, one.why || '']), said_first: (run.coverage || {}).said || [] }); })()"""
VERSIONS = """(() => { const s = window.noir.store; return JSON.stringify(s.artifactsOf(%s).slice().reverse().map((one) => ({ state: one.state, by: one.by, edited: Boolean(one.edited), kept: one.kept || null,
  draft: one.draft || null, text: one.text }))); })()"""
COLUMN = """(() => { const t = %s; const col = [...document.querySelectorAll('.col')].find((c) => t(c.querySelector('.col-task')) === %s); if (!col) return JSON.stringify(null);
  return JSON.stringify({ who: t(col.querySelector('.col-name')), state: t(col.querySelector('.col-state')),
    nodes: [...col.querySelectorAll('.node')].map((n) => ({ label: t(n.querySelector('.node-label')), by: t(n.querySelector('.node-by')), line: t(n.querySelector('.node-line')), buttons: [...n.querySelectorAll('button')].map(t) })) }); })()"""
CARDS_OVER = """(() => { const t = %s; return JSON.stringify([...document.querySelectorAll('.outc')].filter((c) => t(c.querySelector('.outc-title')) === %s).map((c) => t(c.querySelector('.outc-foot > span')))); })()"""
REVIEW = """(() => { const t = %s; if (!document.querySelector('.review-bar')) return JSON.stringify(null);
  return JSON.stringify({ title: t(document.querySelector('.review-title h1')), bar: [...document.querySelectorAll('.review-bar button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')),
    keep: t(document.querySelector('.review-keep')), tabs: [...document.querySelectorAll('.review-tools .segment')].map(t) }); })()""" % T
SET = """(() => { const one = document.querySelector(%s); if (!one) return 'no box'; one.value = %s; one.dispatchEvent(new Event('input', { bubbles: true })); return 'written'; })()"""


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
        seen = js(window, code)
        if seen:
            return seen
        time.sleep(0.25)
    return ""


def press(window, label, where="body", nth=0):
    out = js(window, "(() => { const all = [...document.querySelectorAll(%s + ' button')].filter((b) => b.innerText.trim() === %s && !b.disabled); const one = all[%d]; if (!one) return 'no button'; one.click(); return 'pressed'; })()"
             % (q(where), q(label), nth))
    time.sleep(0.6)
    return out


def go(window, where):
    js(window, f"window.noir.app.go({q(where)})")
    time.sleep(0.8)


def choose(window, title):
    out = js(window, "(() => { const one = [...document.querySelectorAll('.cw-row')].find((row) => row.querySelector('.cw-title').innerText.trim() === %s); if (!one) return 'no row'; one.click(); return 'chosen'; })()" % q(title))
    time.sleep(0.6)
    return out


def note(what, seen):
    report["steps"].append({"what": what, "seen": seen})
    return seen


def detail(window):
    return got(window, DETAIL) or {}


def the_task(window):
    return got(window, TASK % q(THING))


def run_to_its_end(window, task, before, seconds=300):
    """Wait for a run of the task that was not there `before` to end, by the page's own record of it."""
    wait_for(window, "(() => { const runs = window.noir.store.runsOf(%s); return runs.length > %d && runs[0].ended ? 'yes' : ''; })()" % (q(task), before), seconds)
    time.sleep(0.8)
    return got(window, RUN % (q(task), 0))


def on_disk():
    """Everything the play's Noir kept, as text: nothing of a secret may be in it."""
    return "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in sorted(HOME.rglob("*")) if path.is_file() and path.suffix in (".json", ".md", ".txt", ".log"))


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name, dimmed=False):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Kept only when
    it is in the page's own colours; with a dialog open the page behind is dimmed, so there it must be dark all over."""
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
    dots = list(image.resize((160, 100), Image.NEAREST).get_flattened_data())
    own = sum(1 for dot in dots if dot in OWN) / len(dots)
    dark = sum(1 for dot in dots if max(dot) < 70) / len(dots)
    keep = bool(drawn) and (own > 0.5 or dark > 0.85)  # this look is dark all over, dialog or not
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "share in the page's own colours": round(own, 2), "share that is dark": round(dark, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")


def part_of(draft, number):
    """Every part of the draft whose label starts with this question's number, as one (as the plans were counted)."""
    mine = [one for one in (draft or {}).get("parts") or [] if re.match(rf"\D*{number}(\D|$)", str(one.get("part", "")))]
    return {"answer": "\n".join(one.get("answer", "") for one in mine), "needs": " ".join(one.get("needs", "") for one in mine).strip(), "unsure": any(one.get("unsure") for one in mine)}


def counted(draft):
    held = {fact["id"]: all(re.search(pattern, part_of(draft, fact["part"])["answer"], re.I) for pattern in fact["all"]) for fact in SHEET["facts"]}
    flags = {flag["id"]: bool(part_of(draft, flag["part"])["needs"]) if flag["field"] == "needs_from_you" else bool(part_of(draft, flag["part"])["unsure"] or part_of(draft, flag["part"])["needs"])
             for flag in SHEET["flags"]}
    return {"facts held": sum(held.values()), "of": len(held), "not held": [name for name, yes in held.items() if not yes], "the two it can't answer, flagged": flags}


# ------------------------------------------------------------ the first window


def first(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.2)
    report["opened on"] = js(window, "window.noir.app.route()")

    # 1. the assignment, with no Space for its course yet: one is made, with the course's folder
    go(window, "coursework")
    wait_for(window, "document.querySelectorAll('.cw-row').length ? 'yes' : ''", 30)
    rows = got(window, "JSON.stringify([...document.querySelectorAll('.cw-row .cw-title')].map((one) => one.innerText.trim()))")
    choose(window, THING)
    before = note("the assignment, no Space yet", detail(window))
    made = press(window, "Make a Space for it", ".cw-detail")
    sheet = note("the sheet", got(window, DIALOG))
    folder = press(window, "Choose a folder", "#layer .dialog")
    time.sleep(0.5)
    spaces = press(window, "Make the Spaces", "#layer .dialog")
    wait_for(window, "document.querySelector('#layer .dialog') ? '' : 'yes'", 8)
    choose(window, THING)
    bare = note("with a Space, nothing added", detail(window))
    picture(window, "1_nothing_added_yet")
    check["1. a Space for the course"] = {"rows": rows, "before": before.get("buttons"), "pressed": [made, folder, spaces], "heads": bare.get("heads"), "the draft says": bare.get("quiet"),
                                          "holds": THING in rows and "Midterm 2" in rows and made == folder == spaces == "pressed" and "The draft" in bare.get("heads", [])
                                          and "A draft is written from what it asks. Add that above first." in bare.get("quiet", []) and "Draft it" not in bare.get("buttons", [])}

    # 2. its instructions, pasted; the Writer still runs on this computer, so no draft is offered, and the page says what to do
    pasted = press(window, "Paste them", ".cw-detail")
    wrote = js(window, SET % (q("#layer .dialog textarea"), q(ASKS)))
    added = press(window, "Add them", "#layer .dialog")
    wait_for(window, "document.querySelector('#layer .dialog') ? '' : 'yes'", 8)
    local = note("instructions added, the Writer on this computer", detail(window))
    check["2. on this computer, no draft"] = {"pressed": [pasted, wrote, added], "the draft says": [line for line in local.get("quiet", []) if line.startswith("A draft is written by")], "buttons": local.get("buttons"),
                                              "holds": [pasted, wrote, added] == ["pressed", "written", "pressed"] and "Draft it" not in local.get("buttons", []) and "Open Agents" in local.get("buttons", [])
                                              and any("Writer runs on this computer" in line for line in local.get("quiet", []))}

    # 3. the Claude plan switched on in this play's own Noir, asked about first, and the Writer set to it on its own form
    go(window, "connections")
    wait_for(window, "[...document.querySelectorAll('.conn h2')].some((h) => h.innerText.trim() === 'Your Claude plan') ? 'yes' : ''", 60)
    time.sleep(0.6)
    card = next((one for one in got(window, CARDS) if one["name"] == "Your Claude plan"), {})
    note("the Claude plan's card", card)
    use = js(window, IN_CARD % (q("Your Claude plan"), q("Use it for agents")))
    time.sleep(0.6)
    asked = note("asked first", got(window, DIALOG))
    used = press(window, "Use it", "#layer .dialog")
    wait_for(window, "(() => { const c = [...document.querySelectorAll('.conn')].find((x) => x.querySelector('h2').innerText.trim() === 'Your Claude plan'); return c && c.querySelector('.status').innerText.trim() === 'On' ? 'yes' : ''; })()", 30)
    writer = got(window, "(() => { const one = window.noir.starter.agentOf('writer'); return JSON.stringify({ id: one.id, model: one.model }); })()")
    js(window, f"window.noir.app.select('agent', {q(writer['id'])})")
    time.sleep(0.6)
    edit = press(window, "Edit", "#inspector")
    form = note("the Writer's form", got(window, RUNS_ON))
    chosen = js(window, CHOOSE_MODEL % q("Sonnet"))
    time.sleep(0.4)
    after = note("a plan's model chosen", got(window, RUNS_ON))
    saved = press(window, "Save", "#layer .dialog")
    wait_for(window, "document.querySelector('#layer .dialog') ? '' : 'yes'", 8)
    js(window, "window.noir.app.select(null, null, true)")
    now = got(window, "(() => { const one = window.noir.starter.agentOf('writer'); return JSON.stringify({ model: one.model, on: one.on || null, label: window.noir.store.runsOn(one).label }); })()")
    check["3. the plan on, the Writer set to it"] = {"card before": card, "asked": (asked or {}).get("title"), "pressed": [use, used, edit, chosen, saved], "the form says": (after or {}).get("says"), "the Writer": now,
                                                    "holds": card.get("status") == "Signed in · off" and (asked or {}).get("title") == "Use Your Claude plan for agents?" and [use, used, edit, chosen, saved] == ["pressed", "pressed", "pressed", "chosen", "pressed"]
                                                    and now["model"].startswith(f"{CLAUDE_CODE}:") and "sonnet" in now["model"] and (now["on"] or {}).get("company") == "Anthropic" and breaks["started"] == 0}

    # 4. the draft is offered: who writes it and where is said before the press, and the press asks first with what is given
    go(window, "coursework")
    choose(window, THING)
    ready = note("ready to draft", detail(window))
    picture(window, "2_ready_to_draft")
    pressed = press(window, "Draft it", ".cw-detail")
    question = note("the question", got(window, DIALOG))
    picture(window, "3_the_question", dimmed=True)
    check["4. asked first"] = {"says": [line for line in ready.get("quiet", []) if line.startswith("Writer writes it")], "question": question,
                               "holds": pressed == "pressed" and any("go to Anthropic" in line for line in ready.get("quiet", [])) and question and question["title"] == f"Draft {THING}?"
                               and f"Writer will be given, in {COURSE}: {THING} · instructions, and {COURSE} to take course files from." in question["text"]
                               and "Noir's own code chooses which files go with the draft" in question["text"] and "dated from " in question["text"]
                               and "They go to Anthropic" in question["text"] and "Nothing is handed in." in question["text"] and breaks["started"] == 0 and the_task(window) is None}

    # 5. yes: the engine collects and chooses in code, and the plan writes the whole draft in one call
    began = time.time()
    press(window, "Draft it", "#layer .dialog")
    wait_for(window, "window.noir.store.all('tasks').some((t) => t.draft) ? 'yes' : ''", 15)
    task = the_task(window)
    go(window, "operations")
    time.sleep(0.6)
    working = note("Workflow, while it runs", got(window, COLUMN % (T, q(THING))))
    picture(window, "4_workflow_while_it_runs")
    go(window, "coursework")
    choose(window, THING)
    time.sleep(0.5)
    while_running = note("the page, while it runs", detail(window))
    run = note("the first run", run_to_its_end(window, task["id"], 0))
    took = round(time.time() - began, 1)
    go(window, "coursework")
    choose(window, THING)
    time.sleep(0.6)
    drafted = note("the draft", detail(window))
    picture(window, "5_the_draft")
    versions = got(window, VERSIONS % q(task["id"]))
    draft = versions[-1]["draft"] if versions and versions[-1].get("draft") else {}
    count = counted(draft)
    report["the draft, counted as the plans were"] = count
    report["the first draft"] = {"seconds": run.get("seconds"), "from the press": took, "plan": run.get("plan"), "parts": len(draft.get("parts", [])), "flags": draft.get("flags"), "rests": draft.get("rests"), "note": draft.get("note")}
    (MADE / "draft-from-the-window.md").write_text(f"# {THING}: the first draft, as the window got it\n\n{versions[-1]['text'] if versions else ''}\n", encoding="utf-8")
    plan = run.get("plan") or {}
    lecture = next((name for name in plan.get("sent") or [] if "Lecture 9" in name), "")
    left = {name: why for name, read, why in run.get("ledger", []) if read == "none"}
    check["5. drafted in one call"] = {"task": task, "Workflow while it ran": working, "the page while it ran": while_running.get("buttons"), "stages": run.get("stages"), "steps": run.get("steps"),
                                       "sent": plan.get("sent"), "calls": plan.get("calls"), "company": plan.get("company"), "left out": left, "answers asked of the app": breaks["started"],
                                       "holds": run.get("state") in ("review", "done") and the_task(window)["status"] == "review" and plan.get("calls") == 1 and plan.get("company") == "Anthropic" and breaks["started"] == 1
                                       and [key for key, _, _ in run["stages"]] == ["collect", "choose", "draft", "check"] and [by for _, _, by in run["stages"]] == ["code", "code", "", "code"]
                                       and bool(lecture) and not any("Lecture 4" in name or "Syllabus" in name for name in plan.get("sent") or []) and plan["sent"][0] == "what the assignment asks"
                                       and any("Lecture 4" in name for name in left) and any("Syllabus" in name for name in left)
                                       and any(step.startswith(f"Chose 1 of 3 in {COURSE}") for step in run["steps"]) and "Draft it" not in while_running.get("buttons", [])
                                       and task["draft"]["since"] < task["draft"]["until"]}
    check["6. the draft, part by part"] = {"version": drafted.get("ver"), "parts": [(one["name"], one["tag"], one["look"]) for one in drafted.get("parts", [])], "counted": count,
                                          "written from": [line for line in drafted.get("quiet", []) if line.startswith("Written from")], "buttons": drafted.get("buttons"),
                                          "holds": drafted.get("ver", "").startswith("Version 1") and "written by Writer" in drafted.get("ver", "") and len(drafted.get("parts", [])) >= 5
                                          and drafted["parts"][0]["name"] == "Part 1" and any(one["look"] for one in drafted["parts"]) and "I've checked it" in drafted["buttons"] and "Send" in drafted["buttons"]
                                          and any("1 course file" in line and "Lecture 9" in line for line in drafted.get("quiet", []))}

    # 7. a part rewritten by the user: Noir's version is kept as it wrote it, and the user's own waits in its place
    press(window, "Rewrite this part", ".cw-detail", 0)
    wrote = js(window, SET % (q(".cw-part.editing textarea"), q(MINE)))
    picture(window, "6_rewriting_a_part")
    kept_words = press(window, "Keep my words", ".cw-detail")
    mine = note("after the rewrite", detail(window))
    picture(window, "7_your_own_version")
    versions = got(window, VERSIONS % q(task["id"]))
    go(window, "operations")
    time.sleep(0.6)
    column = note("Workflow, after the rewrite", got(window, COLUMN % (T, q(THING))))
    picture(window, "8_workflow_your_version")
    check["7. a part of the user's own"] = {"pressed": [wrote, kept_words], "version": mine.get("ver"), "part 1": (mine.get("parts") or [{}])[0], "versions": [(one["state"], one["by"], one["edited"]) for one in versions],
                                           "Workflow": column, "answers asked of the app": breaks["started"],
                                           "holds": [wrote, kept_words] == ["written", "pressed"] and "you changed version 1" in mine.get("ver", "") and mine["parts"][0]["tag"] == "Yours" and mine["parts"][0]["text"] == MINE
                                           and [(one["state"], one["by"], one["edited"]) for one in versions] == [("earlier", "Writer", False), ("review", "You", True)] and breaks["started"] == 1
                                           and bool(column) and column["state"] == "Result to review" and column["nodes"][-1]["line"] == "Version 2, with your changes, is ready to read."
                                           and [node["by"] for node in column["nodes"]] == [CODE, CODE, "", CODE, ""]}

    # 8. sent back with what to change: one more call, and the user's own part comes back word for word
    go(window, "coursework")
    choose(window, THING)
    wrote = js(window, SET % (q(".cw-change input"), q(CHANGE)))
    began = time.time()
    sent = press(window, "Send", ".cw-detail")
    again = note("the second run", run_to_its_end(window, task["id"], 1))
    took = round(time.time() - began, 1)
    go(window, "coursework")
    choose(window, THING)
    time.sleep(0.6)
    changed = note("the draft, written again", detail(window))
    picture(window, "9_written_again")
    versions = got(window, VERSIONS % q(task["id"]))
    newest = versions[-1].get("draft") or {}
    report["the second draft"] = {"seconds": again.get("seconds"), "from the press": took, "plan": again.get("plan"), "counted": counted(newest), "flags": newest.get("flags")}
    (MADE / "draft-written-again.md").write_text(f"# {THING}: written again with “{CHANGE}”\n\n{versions[-1]['text'] if versions else ''}\n", encoding="utf-8")
    back = drafting.PUT_BACK.format(parts="part", labels=(newest.get("parts") or [{}])[0].get("part", ""))
    check["8. written again, the user's part kept"] = {"pressed": [wrote, sent], "version": changed.get("ver"), "part 1": (changed.get("parts") or [{}])[0], "steps": again.get("steps"), "sent": (again.get("plan") or {}).get("sent"),
                                                      "versions": [(one["state"], one["by"]) for one in versions], "answers asked of the app": breaks["started"],
                                                      "holds": [wrote, sent] == ["written", "pressed"] and changed.get("ver", "").startswith("Version 3") and changed["parts"][0]["tag"] == "Yours" and changed["parts"][0]["text"] == MINE
                                                      and (again.get("plan") or {}).get("calls") == 1 and breaks["started"] == 2 and back in again["steps"]
                                                      and "your earlier draft" in again["plan"]["sent"] and [(one["state"], one["by"]) for one in versions] == [("earlier", "Writer"), ("earlier", "You"), ("review", "Writer")]}

    # 9. kept as a file from its review, on the user's own press, and checked off; nothing is handed in anywhere
    opened_review = press(window, "Every version, and keeping it as a file", ".cw-detail")
    wait_for(window, "document.querySelector('.review-bar') ? 'yes' : ''", 10)
    time.sleep(0.6)
    review = note("the review", got(window, REVIEW))
    picture(window, "10_the_review")
    there = Path(FOLDER) / f"{THING} - Draft.md"
    before_press = there.exists()
    save = press(window, "Approve and save", ".review-bar")
    wait_for(window, "(() => { const one = window.noir.store.all('tasks').find((t) => t.draft); return one && one.status === 'completed' ? 'yes' : ''; })()", 20)
    time.sleep(0.8)
    text = there.read_text(encoding="utf-8") if there.exists() else ""
    go(window, "coursework")
    choose(window, THING)
    done = note("checked", detail(window))
    picture(window, "11_checked")
    go(window, "operations")
    time.sleep(0.6)
    cards = got(window, CARDS_OVER % (T, q(THING)))
    check["9. kept and checked"] = {"pressed": [opened_review, save], "review": review, "there before the press": before_press, "the file": str(there), "its first lines": text[:300], "after": done.get("quiet"),
                                   "buttons": done.get("buttons"), "Workflow's cards": cards,
                                   "holds": [opened_review, save] == ["pressed", "pressed"] and bool(review) and "Approve and save" in review["bar"] and str(there) in review["keep"] and not before_press
                                   and MINE in text and "(yours)" in text and the_task(window)["status"] == "completed" and "I've checked it" not in done.get("buttons", [])
                                   and "You checked this draft. It is kept here, and handing it in is yours to do." in done.get("quiet", [])
                                   and sorted(cards) == ["Approved", f"Sent back: {CHANGE}"]}

    # 10. an exam is offered no draft
    go(window, "coursework")
    choose(window, "Midterm 2")
    exam = note("an exam", detail(window))
    check["10. no draft for an exam"] = {"heads": exam.get("heads"), "holds": exam.get("title") == "Midterm 2" and "The draft" not in exam.get("heads", []) and "Draft it" not in exam.get("buttons", [])}

    # 11. nothing went wrong on the page, nothing was opened, and the calendar's link is in no file
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    time.sleep(1.2)
    held = on_disk()
    check["11. clean"] = {"errors": report["errors on the page"], "opened": opened, "answers asked of the app": breaks["started"],
                          "holds": report["errors on the page"] == [] and opened == [] and FEED not in held and breaks["started"] == 2}


CODE = "Noir's own code, on this computer. No AI."

# ------------------------------------------------------------ the same folder, opened again


def again(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.5)
    go(window, "coursework")
    wait_for(window, "document.querySelectorAll('.cw-row').length ? 'yes' : ''", 30)
    choose(window, THING)
    time.sleep(0.6)
    seen = note("opened again", detail(window))
    picture(window, "12_opened_again")
    task = the_task(window)
    versions = got(window, VERSIONS % q(task["id"])) if task else []
    writer = got(window, "(() => { const one = window.noir.starter.agentOf('writer'); return JSON.stringify({ model: one.model }); })()")
    check["1. as it stood"] = {"version": seen.get("ver"), "part 1": (seen.get("parts") or [{}])[0].get("tag"), "says": seen.get("quiet"), "versions": [(one["state"], one["by"]) for one in versions], "the Writer": writer,
                              "holds": bool(task) and task["status"] == "completed" and seen.get("ver", "").startswith("Version 3") and seen["parts"][0]["tag"] == "Yours" and seen["parts"][0]["text"] == MINE
                              and [(one["state"], one["by"]) for one in versions] == [("earlier", "Writer"), ("earlier", "You"), ("approved", "Writer")] and bool(versions[-1].get("kept"))
                              and "You checked this draft. It is kept here, and handing it in is yours to do." in seen.get("quiet", []) and "sonnet" in writer["model"]}
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["2. no error, and nothing was asked of the plan"] = {"errors": report["errors on the page"], "started": breaks["started"], "holds": report["errors on the page"] == [] and breaks["started"] == 0}


# ------------------------------------------------------------ the window

breaks = {"started": 0}


def app_started(command, **more):
    """How the plan's app is started for an answer: as Noir starts it. Counted, so the play knows how many answers it asked for."""
    breaks["started"] += 1
    return plans._openly(command, **more)


class Played(workspace.Bridge):
    def pick(self, folder=True):  # Windows' own folder dialog, answered by the play: the made-up course's folder
        return FOLDER

    def open_link(self, link):  # written down, not opened: the play starts no browser
        opened.append(link)
        return True

    def open_file(self, place):
        opened.append(place)
        return True


keys = MemoryKeys()
if PART == "again":
    keys.held.update(json.loads((MADE / "keys.json").read_text(encoding="utf-8")))
places = Connections(keys=keys)
if PART == "first":
    connected = places.connect("canvas", "feed", {"link": f"{BASE}{FEED}"})
    report["connected before the window opened"] = {"ok": connected.get("ok"), "found": connected.get("found"), "why": connected.get("why", "")}
there = plans.Plans(popen=app_started)
bridge = Played(SavedWorkspace(saved_path()), connections=places, plans=there)
bridge._runtime = Runtime(bridge._tell, plans=there)
places.watch(bridge._told_places)


def play(window):
    try:
        {"first": first, "again": again}[PART](window)
        report["ran to its end"] = True
        report["every check holds"] = all(one.get("holds") for one in report["checks"].values())
        report["answers asked of the plan's app"] = breaks["started"]
        if PART == "first":
            (MADE / "keys.json").write_text(json.dumps(keys.held), encoding="utf-8")
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        places.stop()
        for one in list(webview.windows):
            try:
                one.destroy()
            except Exception:
                pass


x, y, width, height = workspace.open_size(workspace._work_area())
window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                               min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
bridge._window = window
window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)
window.events.closed += closed.set
window.events.closed += places.stop
webview.start(play, window)
(MADE / f"real_window_{PART}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
