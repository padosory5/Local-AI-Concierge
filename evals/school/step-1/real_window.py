"""The school pilot, step 1, in the real window (19 December 2026): Connections and what is due.

The real window, the real bridge and Noir's real Connections, on a temporary data folder. Canvas is
played by a stand-in on this computer only (127.0.0.1): made-up courses, made-up things with dates
set around the moment of the play, a made-up token and a made-up calendar link. Nothing here reaches
the internet, no model is asked anything, and the computer's real password store is never touched:
the play's password store is memory (MemoryKeys), and the second window is given what the first one
held, as Windows' own store would have kept it. A row's Open is written down, not opened, so the
play opens nothing in the browser.

    python real_window.py            # plays both windows, one after the other, and writes real_window.json

The page's own buttons are pressed and its own boxes filled by script; no real mouse or keys.

The pictures and the record are put here only when both windows played to the end with every check
holding. A window closed by hand part-way ends the play, which says so and leaves what is here as it
was: the third play of 19 December was closed that way, and had written half a record over a whole one.
"""
import ctypes
import json
import os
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
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MADE_UP = "made-up-token-for-the-play-4417"
FEED_PATH = "/feeds/calendars/user_MadeUpForThePlay.ics"

if len(sys.argv) < 4:
    # The parent: a data folder and a port of its own, then the two windows, each in a program of its own.
    import socket

    home = tempfile.mkdtemp(prefix="noir-school-step-1-")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    made = Path(tempfile.mkdtemp(prefix="noir-school-step-1-made-"))
    report = {"home": home, "the stand-in Canvas": f"http://127.0.0.1:{port}"}
    for part in ("first", "again"):
        done = subprocess.run([sys.executable, __file__, part, home, str(port), str(made)], capture_output=True, text=True, encoding="utf-8", timeout=300)
        found = made / f"real_window_{part}.json"
        report[part] = json.loads(found.read_text(encoding="utf-8")) if found.exists() else {"error": done.stderr[-3000:]}
        if found.exists():
            found.unlink()
        if done.returncode or report[part].get("error") or not report[part].get("every check holds"):
            report[part]["stderr"] = done.stderr[-3000:]
            break
    whole = all(report.get(part, {}).get("every check holds") for part in ("first", "again"))
    if whole:  # only a play that went to its end takes the place of what is here
        for file in sorted(made.glob("*.png")):
            shutil.copyfile(file, HERE / file.name)
        (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    brief = {part: {key: value for key, value in report.get(part, {}).items() if key not in ("steps", "trace")} for part in ("first", "again")}
    print(json.dumps(brief, indent=1, ensure_ascii=False))
    print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {made}")
    sys.exit(0 if whole else 1)

PART, HOME, PORT, MADE = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.connections import Connections, MemoryKeys, canvas, connections_path  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

BASE = f"http://127.0.0.1:{PORT}"
OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)
report = {"part": PART, "steps": [], "pictures": {}, "checks": {}}
q = json.dumps

# ------------------------------------------------------------ the stand-in Canvas

school = {"asked": [], "down": False, "handed_in": set()}
NOW = datetime.now().astimezone()


def local(days, hour, minute=0):
    return (NOW + timedelta(days=days)).replace(hour=hour, minute=minute, second=0, microsecond=0).astimezone(timezone.utc)


def stamp(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


COURSES = [{"id": 1, "course_code": "BIO 201", "name": "Biology"}, {"id": 2, "course_code": "MATH 240", "name": "Calculus II"}, {"id": 3, "course_code": "ENGL 110", "name": "Composition"}]
THINGS = [  # (id, course, title, when, kind, handed in?, missing?)
    (1, 1, "Lab report 3", local(-2, 23, 59), "assignment", False, True),
    (2, 2, "Problem set 9", local(0, 23, 59), "assignment", False, False),
    (3, 3, "Reading response", local(2, 17), "assignment", True, False),
    (4, 1, "Quiz 6", local(3, 14), "quiz", False, False),
    (6, 2, "Midterm review session", local(4, 10), "calendar_event", None, False),
    (5, 3, "Essay draft", local(5, 23, 59), "assignment", False, False),
    (7, 1, "Final project proposal", local(12, 23, 59), "assignment", False, False),
    (8, 3, "Winter reading list", local(20, 9), "assignment", False, False),
    (9, 1, "Lab is closed on Friday", local(1, 9), "announcement", None, False),
]
CODES = {one["id"]: one["course_code"] for one in COURSES}


def row(ident, course, title, when, kind, handed, missing):
    handed = True if ident in school["handed_in"] else handed
    return {"context_type": "Course", "course_id": course, "plannable_id": str(ident), "plannable_type": kind, "plannable_date": stamp(when), "plannable": {"title": title},
            "submissions": False if handed is None else {"submitted": bool(handed), "missing": bool(missing and not handed), "excused": False, "graded": False},
            "planner_override": None, "html_url": f"/courses/{course}/assignments/{ident}"}


def calendar():
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0"]
    for ident, course, title, when, kind, _, _ in THINGS[:-1]:
        lines += ["BEGIN:VEVENT", f"UID:event-{'calendar-event' if kind == 'calendar_event' else 'assignment'}-{ident}", f"DTSTART:{when.strftime('%Y%m%dT%H%M%SZ')}",
                  f"SUMMARY:{title} [{CODES[course]}]", f"URL:{BASE}/calendar?include_contexts=course_{course}#assignment_{ident}", "END:VEVENT"]
    return "\r\n".join(lines + ["END:VCALENDAR", ""])


class Canvas(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, code, body, kind="application/json", more=None):
        raw = (body if isinstance(body, str) else json.dumps(body)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        for name, value in (more or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        path, query = urlsplit(self.path).path, parse_qs(urlsplit(self.path).query)
        given = self.headers.get("Authorization", "")
        # What is written down of a request never holds the token: only whether one came, and whether it was the right one.
        school["asked"].append({"path": path, "token": "right" if given == f"Bearer {MADE_UP}" else "wrong" if given else "none", "page": query.get("page", [""])[0]})
        if school["down"]:
            return self.answer(503, "down for maintenance", "text/plain")
        if path == FEED_PATH:
            return self.answer(200, calendar(), "text/calendar")
        if given != f"Bearer {MADE_UP}":
            return self.answer(401, {"errors": [{"message": "Invalid access token."}]})
        if path == "/api/v1/courses":
            return self.answer(200, COURSES)
        if path == "/api/v1/planner/items":
            rows = [row(*one) for one in THINGS]
            if query.get("page") == ["2"]:
                return self.answer(200, rows[6:])
            return self.answer(200, rows[:6], more={"Link": f'<{BASE}/api/v1/planner/items?page=2&per_page=100>; rel="next"'})
        return self.answer(404, {"errors": [{"message": "The specified resource does not exist."}]})


server = ThreadingHTTPServer(("127.0.0.1", PORT), Canvas)
threading.Thread(target=server.serve_forever, daemon=True).start()

# ------------------------------------------------------------ reading and pressing the page

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason)));"
SIDE = """(() => { const one = [...document.querySelectorAll('#sidebar .nav-item')].find((x) => x.innerText.trim() === %s); if (!one) return 'no such line'; one.click(); return 'pressed'; })()"""
CARDS = """(() => { const t = %s; return JSON.stringify([...document.querySelectorAll('.conn')].map((card) => ({ name: t(card.querySelector('h2')), status: t(card.querySelector('.status')),
  facts: [...card.querySelectorAll('.fact')].map((f) => t(f)), said: [...card.querySelectorAll('.part-quiet')].map((p) => t(p)), buttons: [...card.querySelectorAll('button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')) }))); })()""" % T
PRESS = """(() => { const one = [...document.querySelectorAll(%s)].find((x) => x.innerText.trim() === %s); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""
FORM = """(() => { const t = %s, pane = document.querySelector('#layer .dialog'); if (!pane) return JSON.stringify(null);
  return JSON.stringify({ title: t(pane.querySelector('h2')), ways: [...pane.querySelectorAll('.choice')].map((c) => t(c.querySelector('b')) + (c.getAttribute('aria-pressed') === 'true' ? ' (chosen)' : '')),
    fields: [...pane.querySelectorAll('.field')].filter((f) => f.querySelector('input')).map((f) => ({ label: t(f.querySelector('.field-label')), hint: t(f.querySelector('.field-hint')), box: f.querySelector('input').type,
      filled: f.querySelector('input').type === 'password' ? Boolean(f.querySelector('input').value) : f.querySelector('input').value })),
    facts: [...pane.querySelectorAll('.fact')].map((f) => t(f)), said: [...pane.querySelectorAll('p.part-quiet')].filter((p) => !p.hidden).map((p) => t(p)),
    buttons: [...pane.querySelectorAll('.dialog-foot button')].map((b) => t(b)) }); })()""" % T
TYPE = """(() => { const field = [...document.querySelectorAll('#layer .dialog .field')].find((f) => f.querySelector('.field-label') && f.querySelector('.field-label').innerText.trim() === %s);
  if (!field) return 'no such box'; field.querySelector('input').value = %s; return 'filled'; })()"""
DUE = """(() => { const t = %s, panel = document.querySelector('.panel.due'); if (!panel) return JSON.stringify(null);
  const out = { head: t(panel.querySelector('.panel-head')), groups: [], said: [...panel.querySelectorAll('.part-quiet, .empty')].map((p) => t(p)), more: t(panel.querySelector('.due-more')) };
  for (const kid of panel.children) {
    if (kid.classList.contains('due-group')) out.groups.push({ label: t(kid), rows: [] });
    if (kid.classList.contains('due-row')) out.groups[out.groups.length - 1].rows.push({ title: t(kid.querySelector('.due-title > span')), tag: t(kid.querySelector('.due-tag')),
      tagIs: (kid.querySelector('.due-tag') || { className: '' }).className, sub: t(kid.querySelector('.due-sub')), faint: kid.classList.contains('done'), open: Boolean(kid.querySelector('button')) });
  }
  return JSON.stringify(out); })()""" % T
COUNT = "(() => { const one = document.querySelector('.count.link'); return one ? one.innerText.trim() + (one.classList.contains('asking') ? ' (amber)' : '') : ''; })()"
TOAST = "(() => { const box = document.getElementById('toast'); return box && !box.hidden ? box.innerText.trim() : ''; })()"
HOLDS = """(() => JSON.stringify({ told: JSON.stringify(window.noir.connections.told() || {}).includes(%s), page: document.documentElement.innerHTML.includes(%s),
  workspace: JSON.stringify(window.noir.store.all('agents')).includes(%s) }))()"""


closed = threading.Event()  # set when the window goes, by the play's own end or by a hand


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


def wait_for(window, code, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        if js(window, code):
            return True
        time.sleep(0.2)
    return False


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
    keep = bool(drawn) and (own > 0.5 or (dimmed and dark > 0.85))
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "share in the page's own colours": round(own, 2), "share that is dark": round(dark, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")


def show_due(window):
    """The Due panel brought into view, as scrolling down Home would: a new workspace's introduction is above it."""
    js(window, "(() => { const panel = document.querySelector('.panel.due'); if (panel) panel.scrollIntoView({ block: 'start' }); })()")
    time.sleep(0.4)


def note(what, seen):
    report["steps"].append({"what": what, "seen": seen})
    return seen


def go(window, where):
    js(window, f"window.noir.app.go({q(where)})")
    time.sleep(0.6)


def on_disk():
    """Every file in the data folder, searched for the made-up token and the made-up link."""
    found = {}
    for path in sorted(HOME.rglob("*")):
        if path.is_file():
            text = path.read_bytes().decode("utf-8", "replace")
            found[str(path.relative_to(HOME)).replace("\\", "/")] = {"token": MADE_UP in text, "link": FEED_PATH in text}
    return found


def kept():
    path = connections_path()
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def asked_since(mark):
    return school["asked"][mark:]


# ------------------------------------------------------------ the first window


def first(window, places, keys, opened):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.2)
    report["opened on"] = js(window, "window.noir.app.route()")

    # 1. nothing connected: nothing is said to be due anywhere, and nothing was asked of anyone
    go(window, "home")
    home = got(window, DUE)
    go(window, "operations")
    check["1. nothing connected"] = {"Due on Home": home, "count on Operations": js(window, COUNT), "asked of the stand-in": len(school["asked"]), "file": kept(),
                                     "holds": home is None and js(window, COUNT) == "" and not school["asked"] and kept() is None}

    # 2. the Connections page, from the side list
    note("Connections in the side list", js(window, SIDE % q("Connections")))
    time.sleep(0.8)
    cards = note("the page", got(window, CARDS))
    picture(window, "1_connections_nothing_connected")
    check["2. the page"] = {"route": js(window, "window.noir.app.route()"), "cards": cards,
                            "holds": js(window, "window.noir.app.route()") == "connections" and len(cards) == 1 and cards[0]["status"] == "Not connected" and cards[0]["buttons"] == ["Connect Canvas"]}

    # 3. the form, drawn from Canvas's declaration
    note("Connect Canvas", js(window, PRESS % (q(".conn button"), q("Connect Canvas"))))
    time.sleep(0.6)
    form = note("the form", got(window, FORM))
    picture(window, "2_connect_canvas_form", dimmed=True)
    check["3. the form"] = {"form": form, "holds": form["title"] == "Connect Canvas" and form["ways"] == ["Access token (chosen)", "Calendar link"]
                            and [(f["label"], f["box"]) for f in form["fields"]] == [("Your school's Canvas address", "text"), ("Access token", "password")] and form["buttons"] == ["Cancel", "Connect"]}

    # 4. a wrong token: said in the form, which stays; nothing is kept anywhere
    js(window, TYPE % (q("Your school's Canvas address"), q(BASE)))
    js(window, TYPE % (q("Access token"), q("a-wrong-made-up-token")))
    mark = len(school["asked"])
    note("Connect, with a wrong token", js(window, PRESS % (q("#layer .dialog-foot button"), q("Connect"))))
    wait_for(window, "(() => { const p = document.querySelector('#layer .dialog p.part-quiet.bad'); return p && !p.hidden ? 'yes' : ''; })()")
    form = note("the form after it", got(window, FORM))
    check["4. a wrong token"] = {"said": form["said"][-1] if form else None, "asked": asked_since(mark), "password store": sorted(keys.held), "file": kept(),
                                 "holds": bool(form) and form["said"][-1] == canvas.REFUSED
                                 and [one["token"] for one in asked_since(mark)] == ["wrong"] and keys.held == {} and kept() is None}

    # 5. the made-up token Canvas accepts: checked, kept in the password store, read at once
    js(window, TYPE % (q("Access token"), q(MADE_UP)))
    mark = len(school["asked"])
    note("Connect, with the token the stand-in accepts", js(window, PRESS % (q("#layer .dialog-foot button"), q("Connect"))))
    wait_for(window, "document.querySelector('#layer .dialog') ? '' : 'yes'")
    toast = js(window, TOAST)
    time.sleep(0.5)
    cards = note("the page", got(window, CARDS))
    picture(window, "3_connections_connected")
    holds = got(window, HOLDS % (q(MADE_UP), q(MADE_UP), q(MADE_UP)))
    file = kept()
    check["5. connected"] = {"toast": toast, "card": cards[0], "asked": asked_since(mark), "password store": sorted(keys.held), "file": file, "the token on disk": on_disk(), "the token in the page": holds,
                             "holds": toast == "Canvas is connected: 3 courses." and cards[0]["status"] == "Connected" and cards[0]["facts"][0] == f"Connected by | Access token · 127.0.0.1:{PORT}"
                             and keys.held == {"canvas:token": MADE_UP} and file["connections"]["canvas"]["values"] == {"address": BASE}
                             and not any(one["token"] or one["link"] for one in on_disk().values()) and not any(holds.values())
                             and [one["path"] for one in asked_since(mark)] == ["/api/v1/courses", "/api/v1/planner/items", "/api/v1/planner/items", "/api/v1/courses"]
                             and all(one["token"] == "right" for one in asked_since(mark))}

    # 6. Home: what is due, sorted by code
    go(window, "home")
    due = note("Due on Home", got(window, DUE))
    show_due(window)
    picture(window, "4_home_due")
    by = {group["label"]: [row["title"] for row in group["rows"]] for group in due["groups"]}
    rows = {row["title"]: row for group in due["groups"] for row in group["rows"]}
    check["6. Home"] = {"due": due, "holds": by == {"Overdue": ["Lab report 3"], "Today": ["Problem set 9"], "Next 7 days": ["Reading response", "Quiz 6", "Midterm review session", "Essay draft"]}
                        and due["head"].startswith("Due | 5 to do | Canvas · read ") and due["more"] == "and 2 more after that"
                        and rows["Lab report 3"]["tag"] == "Missing" and "need" in rows["Lab report 3"]["tagIs"] and rows["Lab report 3"]["sub"].startswith("BIO 201 · was due ")
                        and rows["Problem set 9"]["tag"] == "Not handed in" and rows["Problem set 9"]["sub"] == "MATH 240 · 23:59" and rows["Reading response"]["tag"] == "Handed in" and rows["Reading response"]["faint"]
                        and rows["Midterm review session"]["tag"] == "" and all(row["open"] for row in rows.values()) and "Lab is closed on Friday" not in rows}

    # 7. later things unfold; a row's Open hands its own link to the app's side
    note("and 2 more after that", js(window, PRESS % (q(".panel.due button"), q("and 2 more after that"))))
    time.sleep(0.4)
    more = got(window, DUE)
    js(window, "(() => { const row = [...document.querySelectorAll('.due-row')].find((r) => r.innerText.includes('Problem set 9')); row.querySelector('button').click(); })()")
    time.sleep(0.4)
    check["7. later, and Open"] = {"later": more["groups"][-1], "opened": list(opened),
                                   "holds": more["groups"][-1]["label"] == "Later" and [row["title"] for row in more["groups"][-1]["rows"]] == ["Final project proposal", "Winter reading list"]
                                   and more["more"] == "Show less" and opened == [f"{BASE}/courses/2/assignments/2"]}

    # 8. Operations: the count, amber because something is overdue, and the way to the list
    go(window, "operations")
    count = js(window, COUNT)
    picture(window, "5_operations_due_count")
    js(window, "document.querySelector('.count.link').click()")
    time.sleep(0.5)
    check["8. Operations"] = {"count": count, "led to": js(window, "window.noir.app.route()"), "holds": count == "5 due (amber)" and js(window, "window.noir.app.route()") == "home"}

    # 9. Canvas is down: the list stays, and it says why and how old it is
    school["down"] = True
    note("Read again on the Due panel, with the stand-in down", js(window, "(() => { document.querySelector('.panel.due .icon-btn').click(); return 'pressed'; })()"))
    wait_for(window, "document.querySelector('.panel.due .part-quiet.bad') ? 'yes' : ''")
    down = note("Due on Home", got(window, DUE))
    show_due(window)
    picture(window, "6_home_due_canvas_down")
    go(window, "connections")
    cards = got(window, CARDS)
    check["9. Canvas down"] = {"said": down["said"], "card": cards[0]["status"], "rows": sum(len(group["rows"]) for group in down["groups"]),
                               "holds": down["said"][0].startswith(canvas.TROUBLED.format(host=f"127.0.0.1:{PORT}") + " This is what was read ") and cards[0]["status"] == "Couldn't be read"
                               and sum(len(group["rows"]) for group in down["groups"]) == 8 and cards[0]["buttons"][0] == "Read again"}

    # 10. hours later, with nobody asking: Noir reads again by itself and the window is told (the watcher, hurried along)
    school["down"] = False
    school["handed_in"].add(2)  # Problem set 9 was handed in at Canvas meanwhile
    go(window, "home")
    before = len(school["asked"])
    places.watch(bridge._told_places, every=1.0)  # the same call the real window makes, every few hours there
    told = wait_for(window, "(() => { const row = [...document.querySelectorAll('.due-row')].find((r) => r.innerText.includes('Problem set 9')); return row && row.innerText.includes('Handed in') ? 'yes' : ''; })()", 10)
    places.stop()
    time.sleep(1.2)
    later = note("Due on Home, with no button pressed", got(window, DUE))
    rows = {row["title"]: row for group in later["groups"] for row in group["rows"]}
    check["10. read again by itself"] = {"the page changed": told, "asked": len(school["asked"]) - before, "Problem set 9": rows.get("Problem set 9"), "head": later["head"],
                                         "holds": bool(told) and rows["Problem set 9"]["tag"] == "Handed in" and rows["Problem set 9"]["faint"] and later["head"].startswith("Due | 4 to do | ") and not later["said"]}

    # 11. the other way in: a calendar link. Dates only, said so; the link is a secret too, and the token is forgotten
    go(window, "connections")
    note("Change", js(window, PRESS % (q(".conn button"), q("Change"))))
    time.sleep(0.5)
    change = got(window, FORM)
    js(window, "(() => { [...document.querySelectorAll('#layer .dialog .choice')].find((c) => c.innerText.includes('Calendar link')).click(); })()")
    time.sleep(0.3)
    form = note("the form for a calendar link", got(window, FORM))
    js(window, TYPE % (q("Calendar feed link"), q(BASE + FEED_PATH)))
    mark = len(school["asked"])
    note("Connect", js(window, PRESS % (q("#layer .dialog-foot button"), q("Connect"))))
    wait_for(window, "document.querySelector('#layer .dialog') ? '' : 'yes'")
    toast = js(window, TOAST)
    time.sleep(0.5)
    cards = got(window, CARDS)
    go(window, "home")
    feed = note("Due on Home, from the calendar link", got(window, DUE))
    show_due(window)
    picture(window, "7_home_due_calendar_link")
    holds = got(window, HOLDS % (q(FEED_PATH), q(FEED_PATH), q(FEED_PATH)))
    check["11. a calendar link"] = {"the form to change": change["fields"], "form": form, "toast": toast, "card": cards[0]["facts"][:2], "due": feed, "asked": asked_since(mark), "password store": sorted(keys.held),
                                    "file": kept()["connections"]["canvas"]["values"], "on disk": on_disk(), "in the page": holds,
                                    "holds": change["fields"][0]["filled"] == f"127.0.0.1:{PORT}" and change["fields"][1]["filled"] is False
                                    and [(f["label"], f["box"]) for f in form["fields"]] == [("Calendar feed link", "password")] and toast == "Canvas is connected: 8 dates in your calendar."
                                    and cards[0]["facts"][0] == "Connected by | Calendar link" and [group["label"] for group in feed["groups"]] == ["Today", "Next 7 days", "Later"]
                                    and "A calendar link gives dates only: Noir can't tell what you have handed in." in feed["said"] and all(row["tag"] == "" for group in feed["groups"] for row in group["rows"])
                                    and keys.held == {"canvas:link": BASE + FEED_PATH} and kept()["connections"]["canvas"]["values"] == {}
                                    and not any(one["token"] or one["link"] for one in on_disk().values()) and not any(holds.values())
                                    and all(one["token"] == "none" and one["path"] == FEED_PATH for one in asked_since(mark))}

    # 12. back to the token, which is how the window is left for the next one
    go(window, "connections")
    js(window, PRESS % (q(".conn button"), q("Change")))
    time.sleep(0.5)
    js(window, "(() => { [...document.querySelectorAll('#layer .dialog .choice')].find((c) => c.innerText.includes('Access token')).click(); })()")
    time.sleep(0.3)
    js(window, TYPE % (q("Your school's Canvas address"), q(BASE)))
    js(window, TYPE % (q("Access token"), q(MADE_UP)))
    js(window, PRESS % (q("#layer .dialog-foot button"), q("Connect")))
    wait_for(window, "document.querySelector('#layer .dialog') ? '' : 'yes'")
    time.sleep(0.5)
    check["12. the token again"] = {"password store": sorted(keys.held), "holds": keys.held == {"canvas:token": MADE_UP} and got(window, CARDS)[0]["facts"][0] == f"Connected by | Access token · 127.0.0.1:{PORT}"}
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")


# ------------------------------------------------------------ the same folder, opened again


def again(window, places, keys, opened):
    check = report["checks"]
    mark = len(school["asked"])
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    report["opened on"] = js(window, "window.noir.app.route()")
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due') ? 'yes' : ''")
    time.sleep(1.5)
    due = note("Due on Home", got(window, DUE))
    show_due(window)
    picture(window, "8_opened_again_home")
    by = {group["label"]: [row["title"] for row in group["rows"]] for group in due["groups"]}
    check["13. opened again"] = {"due": due, "asked": asked_since(mark),
                                 "holds": by == {"Overdue": ["Lab report 3"], "Today": ["Problem set 9"], "Next 7 days": ["Reading response", "Quiz 6", "Midterm review session", "Essay draft"]}
                                 and [one["path"] for one in asked_since(mark)] == ["/api/v1/planner/items", "/api/v1/planner/items", "/api/v1/courses"] and all(one["token"] == "right" for one in asked_since(mark))}

    # 14. disconnect: asked first, then nothing of it is listed or kept
    go(window, "connections")
    note("Disconnect", js(window, PRESS % (q(".conn button"), q("Disconnect"))))
    time.sleep(0.5)
    asked = got(window, "(() => { const pane = document.querySelector('#layer .dialog'); return JSON.stringify(pane ? pane.innerText.replace(/\\n+/g, ' | ').trim() : null); })()")
    picture(window, "9_disconnect_asked", dimmed=True)
    note("Disconnect, in the question", js(window, PRESS % (q("#layer .dialog-foot button"), q("Disconnect"))))
    wait_for(window, "(() => { const s = document.querySelector('.conn .status'); return s && s.innerText.trim() === 'Not connected' ? 'yes' : ''; })()")
    cards = got(window, CARDS)
    go(window, "home")
    home = got(window, DUE)
    go(window, "operations")
    check["14. disconnected"] = {"asked": asked, "card": cards[0]["status"], "Due on Home": home, "count on Operations": js(window, COUNT), "password store": sorted(keys.held), "file": kept(),
                                 "holds": "Disconnect Canvas?" in (asked or "") and cards[0]["status"] == "Not connected" and home is None and js(window, COUNT) == "" and keys.held == {}
                                 and kept() == {"version": 1, "connections": {}}}
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")


# ------------------------------------------------------------ the window

opened = []
keys = MemoryKeys()
if PART == "again":
    keys.held["canvas:token"] = MADE_UP  # what the first window's password store held, as Windows' own would have kept it


class Played(workspace.Bridge):
    def open_link(self, link):  # written down, not opened: the play opens nothing in the browser
        opened.append(link)
        return True


places = Connections(keys=keys)
bridge = Played(SavedWorkspace(saved_path()), connections=places)
bridge._runtime = Runtime(bridge._tell)


def play(window):
    try:
        (first if PART == "first" else again)(window, places, keys, opened)
        report["every check holds"] = all(one.get("holds") for one in report["checks"].values())
        report["asked of the stand-in, in all"] = len(school["asked"])
        report["asked anywhere but the stand-in"] = "nothing: the only address given to Noir was the stand-in's"
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        places.stop()
        window.destroy()


x, y, width, height = workspace.open_size(workspace._work_area())
window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                               min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
bridge._window = window
window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)
window.events.closed += closed.set
webview.start(play, window)
server.shutdown()
if not report.get("every check holds") and not report.get("error"):
    report["error"] = "the window was closed before the play ended"
(MADE / f"real_window_{PART}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
