"""The Assignments page, played in the real window: the real window, bridge, Connections, engine and built-in model,
on a temporary data folder, against a made-up Canvas (its calendar link), a made-up Gradescope and a made-up Panopto
on 127.0.0.1. Nothing real is reached: no school, no account, no browser.

What it plays: Home with exams counted apart from work to hand in; a Space for each course; the Assignments page with
what sort each thing is; an assignment's instructions pasted; the course's Panopto folder ticked, and its lectures'
captions fetched by themselves into the course's own folder; a question about the assignment answered by the real
engine from the lectures and the instructions; grades put up at the made-up Gradescope and told at the next check
(never a score); the user's own word for what a thing is; and the same folder opened again.

The stand-in places are the tests' own (tests/test_gradescope_check.py, tests/test_panopto.py, tests/test_coursework.py)
behind a real web server in this program; the window runs in a program of its own for each of its two openings.
Noir's password store is memory, kept between the two openings in the play's own temporary folder. Gradescope's sign-in
window is not opened here (evals/school/gradescope-check plays the real one): the play hands Noir the made-up sign-in
as that window would. Where Noir would open the browser the address is written down. Every picture is the window's own
(PrintWindow), never taken of the screen. The record and the pictures are put here only when the play ran to its end.

Run it from the repository's root:  .venv/Scripts/python evals/school/coursework/real_window.py
"""

import ctypes
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FEED = "/feeds/calendars/user_madeUpForThePlay4410.ics"  # the link is a secret: whoever holds it reads the calendar
PARTS = ("first", "again")
COURSE, LECTURE_FOLDER = "CIVE 310", "CIVE 310 Urban Water Systems"
SCORES = ("41.5", "50.0", "17.5", "20.0")  # the made-up scores Gradescope shows: never to be found on Noir's side
INSTRUCTIONS = ("Problem set 5. For Zone B, size the three parts of storage (equalising, fire and emergency) for a maximum day demand of 18,000 cubic metres. "
                "Show each step of the sum. Hand in one PDF on Gradescope before the deadline.")
ABOUT_IT = "What do I have to hand in for this, and where?"  # asked of the assignment's own instructions
QUESTION = "What are the three parts of storage, and how much equalising storage did the lecture work out?"  # asked of the course's lectures
WORKED = "How did the lecture work out equalising storage?"  # asked of them too: a question about one thing in them

sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

if len(sys.argv) < 4:
    # ------------------------------------------------------------ the parent: the made-up places, then the two windows
    import shutil
    import socket

    def free():
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            return probe.getsockname()[1]

    home = tempfile.mkdtemp(prefix="noir-coursework-")
    made = Path(tempfile.mkdtemp(prefix="noir-coursework-made-"))
    os.environ["LOCALAPPDATA"] = home
    port, back = free(), free()
    BASE = f"http://127.0.0.1:{port}"

    from concierge.connections import panopto  # noqa: E402
    from tests.test_coursework import FOLDER, L7, Folders  # noqa: E402
    from tests.test_gradescope_check import SESSION, Site, course_page, row  # noqa: E402
    from tests.test_panopto import GUEST, L8, L9, lecture  # noqa: E402

    panopto.PORT = back  # the made-up Panopto checks where a sign-in comes back to, as the real one does
    NOW = datetime.now().astimezone()

    def stamp(days, hour=23, minute=59):
        """A moment as Gradescope's own markup writes it, on this computer's own clock."""
        day = (NOW + timedelta(days=days)).date()
        return datetime(day.year, day.month, day.day, hour, minute).astimezone().strftime("%Y-%m-%d %H:%M:%S %z")

    def on(days, hour=23, minute=59):
        day = (NOW + timedelta(days=days)).date()
        return f"DTSTART:{datetime(day.year, day.month, day.day, hour, minute).astimezone().astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"

    def event(uid, title, course, when):
        return f"BEGIN:VEVENT\r\nUID:{uid}\r\n{when}\r\nSUMMARY:{title} [{course}]\r\nEND:VEVENT\r\n"

    CALENDAR = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//made up for the play//EN\r\n"
                + event("event-assignment-1", "Problem set 5", COURSE, on(2))  # Gradescope has it on the same day: one row
                + event("event-assignment-2", "Essay draft", "ENGL 110", on(3))
                + event("event-calendar-event-9", "Midterm 2", COURSE, on(5, 10, 0))  # an exam, on the calendar
                + "".join(event(f"event-calendar-event-{20 + n}", "Lecture", COURSE, on(n, 9, 0)) for n in range(-2, 5))  # the class itself: never an assignment
                + "END:VCALENDAR\r\n")

    site = Site(base=BASE)
    site.terms = [("Fall 2026", [("101", COURSE, "Urban Water Systems"), ("102", "MATH 240", "Linear Algebra")])]
    CIVE = [row("Lab report 2", stamp(-1), "No Submission"), row("Problem set 5", stamp(2), "No Submission", button=True),
            row("Problem set 4", stamp(-6), "Submitted", link="/courses/101/assignments/4/submissions/900"), row("Quiz 3", stamp(4, 14, 0), "No Submission"),
            row("Attendance week 9", stamp(1, 17, 0), "No Submission")]
    site.pages = {"/courses/101": course_page(*CIVE), "/courses/102": course_page(row("Problem set 9", stamp(0), "No Submission", button=True), row("Problem set 10", stamp(7), "No Submission"))}

    def srt(lines):
        return "\r\n".join(f"{n + 1}\r\n{n * 4 // 3600:02d}:{n * 4 // 60 % 60:02d}:{n * 4 % 60:02d},000 --> {(n * 4 + 3) // 3600:02d}:{(n * 4 + 3) // 60 % 60:02d}:{(n * 4 + 3) % 60:02d},500\r\n{line}\r\n" for n, line in enumerate(lines))

    SAID = {L9: (REPO / "evals" / "school" / "step-3" / "lecture.txt").read_text(encoding="utf-8").splitlines(),  # the made-up lecture of step 3: fifty minutes on storage
            L8: ["Good morning, this is lecture eight of Urban Water Systems.", "Today is pipes and head loss.", "Head loss in a pipe grows with the square of the flow.",
                 "Double the flow and you get four times the head loss.", "We use the Hazen-Williams formula for water mains in this course.", "Next time is storage tanks and pressure zones."],
            L7: ["Good morning, this is lecture seven of Urban Water Systems.", "Today is demand.", "Average day demand is what a town uses over a year, divided by 365.",
                 "Maximum day demand is the largest single day, and we design the treatment plant for it.", "Peak hour demand is what the pipes must carry."]}

    class Lectures(Folders):
        """The tests' made-up Panopto with folders, each lecture with words of its own."""

        def __call__(self, method, url, headers=None, params=None, data=None, cookies=None):
            params = dict(params or {})
            if "pageNumber" in params:  # over a real connection a number arrives as its digits: the tests' stand-in is handed the number itself
                params["pageNumber"] = int(params["pageNumber"] or 0)
            self.captions = srt(SAID.get(str(params.get("id", "")).lower(), ["Nothing was said."]))
            return super().__call__(method, url, headers, params, data, cookies)

    lectures = Lectures(base=BASE)
    lectures.lectures = {L9: lecture(L9, "Lecture 9: Storage and pressure zones", 50, 0, base=BASE), L8: lecture(L8, "Lecture 8: Pipes and head loss", 48, 0, base=BASE),
                         L7: lecture(L7, "Lecture 7: Demand", 49, 0, base=BASE), GUEST: lecture(GUEST, "Guest talk: Site visit briefing", 35, 0, captions=None, base=BASE)}
    for ident, ago in ((L9, 2), (L8, 4), (L7, 6), (GUEST, 9)):  # L7 was never watched: it is in the folder, not on the watched list
        lectures.lectures[ident].update(StartTime=(NOW - timedelta(days=ago)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"), FolderDetails={"Id": FOLDER, "Name": LECTURE_FOLDER})
    lectures.folders = {FOLDER: [L9, L8, L7, GUEST]}
    asked, lock = [], threading.Lock()

    class StandIn(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body="", kind="text/html; charset=utf-8", headers=(), cookies=None):
            raw = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            for name, value in headers:
                self.send_header(name, value)
            for name, value in (cookies or {}).items():
                self.send_header("Set-Cookie", f"{name}={value}; Path=/")
            self.end_headers()
            self.wfile.write(raw)

        def _answer(self, method):
            there = urlsplit(self.path)
            path, headers = there.path, {name: value for name, value in self.headers.items()}
            held = SimpleCookie(headers.get("Cookie", ""))
            if path.startswith("/__play/"):  # the play's own: what was asked so far, and the day the grades go up
                if path == "/__play/post":
                    site.pages["/courses/101"] = course_page(CIVE[0], CIVE[1], row("Problem set 4", stamp(-6), "17.5 / 20.0", link="/courses/101/assignments/4/submissions/900"), CIVE[3], CIVE[4],
                                                             row("Midterm 1", None, "41.5 / 50.0", link="/courses/101/assignments/8/submissions/3"))
                if path == "/__play/clear":
                    with lock:
                        asked.clear()
                with lock:
                    return self._send(200, json.dumps(asked), "application/json")
            with lock:
                # What was asked. Of what came with it only the cookies' names and whether a pass came are written down: never a value.
                asked.append({"method": method, "path": "the calendar link" if path == FEED else path, "cookies": sorted(held.keys()), "pass": bool(headers.get("Authorization")), "agent": headers.get("User-Agent", "")[:60]})
            if path == FEED:
                return self._send(200, CALENDAR, "text/calendar; charset=utf-8")
            if path.startswith("/Panopto/"):
                length = int(self.headers.get("Content-Length") or 0)
                typed = self.rfile.read(length).decode("utf-8") if length else ""
                reply = lectures(method, f"{BASE}{path}", headers=headers, params={name: value[0] for name, value in parse_qs(there.query).items()},
                                 data={name: value[0] for name, value in parse_qs(typed).items()}, cookies={name: one.value for name, one in held.items()})
                return self._send(reply.status_code, reply.text, "application/json" if reply._body is not None else "text/plain; charset=utf-8", cookies=reply.cookies)
            reply = site.get(f"{BASE}{path}", headers=headers)
            self._send(reply.status_code, reply.text, headers=[(name, value) for name, value in reply.headers.items()], cookies=reply.cookies)

        def do_GET(self):
            self._answer("GET")

        def do_POST(self):
            self._answer("POST")

    server = ThreadingHTTPServer(("127.0.0.1", port), StandIn)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    report = {"home": home, "the stand-in": BASE}
    for part in PARTS:
        done = subprocess.run([sys.executable, __file__, part, home, str(port), str(made), str(back), SESSION, FOLDER], capture_output=True, text=True, encoding="utf-8", timeout=1500)
        found = made / f"real_window_{part}.json"
        report[part] = json.loads(found.read_text(encoding="utf-8")) if found.exists() else {"error": done.stderr[-3000:]}
        if found.exists():
            found.unlink()
        if done.returncode or report[part].get("error") or not report[part].get("every check holds"):
            report[part]["stderr"] = done.stderr[-3000:]
            break
    server.shutdown()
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

PART, HOME, PORT, MADE, BACK, SESSION, FOLDER = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5]), sys.argv[6], sys.argv[7]
os.environ["LOCALAPPDATA"] = str(HOME)

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.connections import Connections, MemoryKeys, connections_path, panopto  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402
from tests.test_panopto import CLIENT_ID, CLIENT_SECRET, CODE  # noqa: E402

panopto.PORT = BACK
BASE = f"http://127.0.0.1:{PORT}"
OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)
report = {"part": PART, "steps": [], "pictures": {}, "checks": {}}
q = json.dumps
closed = threading.Event()
links_opened = []


def play_asks(what="asked"):
    with urllib.request.urlopen(f"{BASE}/__play/{what}", timeout=10) as reply:
        return json.loads(reply.read().decode("utf-8"))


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


def until(test, seconds=25):
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(0.2)
    return False


def text(window, selector):
    return js(window, "(() => { const one = document.querySelector(%s); return one ? one.innerText : ''; })()" % q(selector)) or ""


def texts(window, selector):
    return got(window, "JSON.stringify([...document.querySelectorAll(%s)].map((one) => one.innerText.replace(/\\n+/g, ' | ')))" % q(selector)) or []


def press(window, label, where="body"):
    out = js(window, "(() => { const one = [...document.querySelectorAll(%s + ' button')].find((b) => b.innerText.trim() === %s && !b.disabled); if (!one) return 'no button'; one.click(); return 'pressed'; })()" % (q(where), q(label)))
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


def kept():
    path = connections_path()
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def on_disk():
    return "\n".join(file.read_text(encoding="utf-8", errors="replace") for file in (connections_path(), saved_path()) if file.exists())


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name, kind="page"):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Kept only when
    it is in the page's own colours (dark all over behind a dialog)."""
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
    for _ in range(50):  # taken the moment a window opens, a picture is its title bar alone: it waits for the window's size
        user.GetWindowRect(handle, ctypes.byref(rect))
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if width >= 800 and height >= 500:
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
    dots = list(image.resize((160, 100), Image.NEAREST).get_flattened_data())
    own = sum(1 for dot in dots if dot in OWN) / len(dots)
    dark = sum(1 for dot in dots if max(dot) < 70) / len(dots)
    keep = bool(drawn) and width >= 800 and height >= 500 and (own > 0.5 or (kind == "dimmed" and dark > 0.85))
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "share in the page's own colours": round(own, 2), "share that is dark": round(dark, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")


CATCH = ("window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message) + ' @ ' + (e.filename || '').split('/').pop() + ':' + e.lineno));"
         " window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason && e.reason.stack || e.reason))); 'ok'")
SECRETS = lambda: (CLIENT_SECRET, SESSION, FEED, "made-up-pass", "made-up-renewing", CODE)  # noqa: E731


def lecture_folder():
    return connections_path().parent / "fetched" / "panopto" / COURSE


def panopto_state():
    return next(one for one in places.listing()["connections"] if one["key"] == "panopto")["state"]


# ---------------------------------------------------------------- the first window


def first(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    js(window, "window.noir.starter.skipAll(); 'ok'")
    go(window, "home")
    wait_for(window, "document.querySelector('.due-summary') ? 'yes' : ''", 30)
    time.sleep(1.5)

    # 1. Home: exams apart from work to hand in; the class's own meetings offered for hiding; no grade is news at a first read
    summary = text(window, ".due-summary")
    tiles = texts(window, ".due-tile")
    picture(window, "01_home_exams_apart_from_work_to_hand_in")
    offer = text(window, ".due-offer")
    check["1. Home"] = {"summary": summary, "tiles": tiles, "offer": offer, "asked of Panopto so far": [one["path"] for one in play_asks() if "/folders/" in one["path"] or "/sessions" in one["path"]],
                        "holds": "2 exams" in summary.split("\n")[0] and tiles[1] == "Exams coming | 2" and tiles[2] == "Grades posted | 0" and "Grade" not in summary.split("To hand in")[0]
                        and "Lab report 2 is overdue" in summary and "“Lecture” in CIVE 310" in offer and not [one for one in play_asks() if "/folders/" in one["path"]]}

    # 2. A Space for each course, then the Assignments page: every course, what sort each thing is by its name, what is overdue first
    note("the courses' sheet", press(window, "Make a Space for each course"))
    wait_for(window, "document.querySelector('#layer .dialog') ? 'yes' : ''", 10)
    note("Make the Spaces", press(window, "Make the Spaces", "#layer"))
    time.sleep(0.8)
    spaces = got(window, "JSON.stringify(window.noir.store.all('spaces').filter((one) => one.course).map((one) => [one.name, window.noir.store.members(one.id).map((who) => who.name)]))")
    go(window, "coursework")
    wait_for(window, "document.querySelector('.cw-row') ? 'yes' : ''", 20)
    rows = texts(window, ".cw-row")
    courses = texts(window, ".cw-course")
    picture(window, "02_the_assignments_page")
    opened = text(window, ".cw-detail h2")
    check["2. the page"] = {"spaces": spaces, "courses": courses, "rows": rows, "open at first": opened,
                            "holds": courses == ["CIVE 310", "ENGL 110", "MATH 240"] and rows[0].startswith("Lab report 2 | Was due") and opened == "Lab report 2"
                            and any(row.startswith("Quiz 3 | Exam | ") for row in rows) and any(row.startswith("Attendance week 9 | Other | ") for row in rows)
                            and any(row.startswith("Midterm 2 | Exam | ") for row in rows) and not any(row.startswith("Lecture") for row in rows)
                            and sum(1 for row in rows if row.startswith("Problem set 5 |")) == 1 and [name for name, _ in spaces] == ["CIVE 310", "ENGL 110", "MATH 240"]}

    # 3. An assignment's instructions, pasted: kept with it in the course's Space, and given to nobody yet
    note("choose", choose(window, "Problem set 5"))
    head = text(window, ".cw-top")
    before = text(window, ".cw-detail")
    note("Paste them", press(window, "Paste them", ".cw-detail"))
    wait_for(window, "document.querySelector('#layer textarea') ? 'yes' : ''", 10)
    js(window, "(() => { const box = document.querySelector('#layer textarea'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); return 'typed'; })()" % q(INSTRUCTIONS))
    picture(window, "03_the_instructions_pasted", "dimmed")
    note("Add them", press(window, "Add them", "#layer"))
    held = got(window, "JSON.stringify(window.noir.store.all('resources').filter((one) => one.about).map((one) => ({ name: one.name, kind: one.kind, about: one.about.title, space: window.noir.store.space(one.space).name, may: window.noir.store.allowed(one.id).map((who) => who.name) })))")
    check["3. instructions"] = {"head": head, "kept": held,
                                "holds": "Canvas · Gradescope" in head and "Nothing added yet." in before
                                and held == [{"name": "Problem set 5 · instructions", "kind": "note", "about": "Problem set 5", "space": "CIVE 310", "may": []}]}

    # 4. The course's lectures: nothing is asked of Panopto until the sheet; after the yes, every lecture in the folder, once
    play_asks("clear")
    line = text(window, ".cw-lectures")
    note("Read them from Panopto", press(window, "Read them from Panopto", ".cw-detail"))
    wait_for(window, "document.querySelector('#layer .dialog input[type=checkbox]') ? 'yes' : ''", 15)
    sheet = text(window, "#layer .dialog")
    ticked = got(window, "JSON.stringify([...document.querySelectorAll('#layer .dialog input[type=checkbox]')].map((one) => one.checked))")
    picture(window, "04_which_folders_are_this_courses", "dimmed")
    asked_for_sheet = [f"{one['method']} {one['path']}" for one in play_asks()]
    began = time.time()
    note("Read them", press(window, "Read them", "#layer"))
    fetched = until(lambda: (panopto_state().get("follows") or [{}])[0].get("count") == 3 and not (panopto_state().get("follows") or [{}])[0].get("busy"), 90)
    took = round(time.time() - began, 1)
    shown = wait_for(window, "(() => { const one = document.querySelector('.cw-lectures'); return one && one.innerText.includes('3 lectures') ? one.innerText : ''; })()", 20)
    picture(window, "05_the_lectures_fetched_by_themselves")
    files = sorted(file.name for file in lecture_folder().iterdir()) if lecture_folder().is_dir() else []
    asked = play_asks()
    folder = got(window, "JSON.stringify(window.noir.store.all('resources').filter((one) => one.from).map((one) => ({ name: one.name, kind: one.kind, space: window.noir.store.space(one.space).name, may: window.noir.store.allowed(one.id).map((who) => who.name) })))")
    check["4. lectures"] = {"before": line, "the sheet": sheet, "ticked": ticked, "asked for the sheet": asked_for_sheet, "seconds to fetch": took, "the page then": shown, "files": files,
                            "asked of the stand-in": sorted({f"{one['method']} {one['path']}" for one in asked}), "the folder in the Space": folder, "the state": panopto_state().get("follows"),
                            "holds": "Noir isn't reading CIVE 310's lectures from Panopto." in line and ticked == [True] and "Nothing in Panopto is changed." in sheet
                            and "Research Analyst may read them in CIVE 310, and nowhere else. It runs on this computer." in sheet
                            and asked_for_sheet and set(asked_for_sheet) == {"GET /Panopto/api/v1/users/me/sessions/viewed"} and fetched  # the watched list alone, page by page until one brings nothing new and len(files) == 3 and all(name.endswith(".srt") for name in files)
                            and files[-1] == f"{(datetime.now() - timedelta(days=2)).date().isoformat()} Lecture 9 Storage and pressure zones.srt"  # named by the day it was here
                            and "1 with no captions yet" in shown and all(one["method"] == "GET" for one in asked)
                            and folder == [{"name": "Lectures · Panopto", "kind": "folder", "space": "CIVE 310", "may": ["Research Analyst"]}]}

    # 5. Two questions about the assignment, answered by the real engine: one from its own instructions, one from the course's lectures
    runtime = bridge.runtime()

    def ask(question, name):
        js(window, "(() => { const box = document.querySelector('.cw-detail .ask-line input'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); return 'typed'; })()" % q(question))
        said = [line for line in text(window, ".cw-detail").split("\n") if line.startswith("Answers come from")]
        began = time.time()
        note("Ask", press(window, "Ask", ".cw-detail .ask-line"))
        over = wait_for(window, "(() => { const s = window.noir.store; const one = s.all('tasks').find((t) => t.question && t.brief === %s); return one && !s.runOf(one.id) && s.runsOf(one.id).length ? 'over' : ''; })()" % q(question), 240)
        took = round(time.time() - began, 1)
        time.sleep(0.8)
        js(window, "(() => { const one = document.querySelector('.cw-detail .ask-item'); if (one) one.scrollIntoView({ block: 'center' }); })()")
        time.sleep(0.5)
        picture(window, name)
        task = got(window, """JSON.stringify((() => { const s = window.noir.store; const one = s.all('tasks').find((t) => t.question && t.brief === %s); if (!one) return null; const run = s.runsOf(one.id)[0];
            return { about: one.about.title, by: (s.assignee(one.id) || {}).name, state: run && run.state, way: run && run.way, inTasks: s.tasksIn(one.space).some((t) => t.id === one.id) }; })())""" % q(question))
        return {"said before asking": said, "over": over, "seconds": took, "answer": text(window, ".cw-detail .ask-item"), "sources": texts(window, ".cw-detail .ask-item .ask-source"), "the task": task}

    ways = texts(window, ".cw-from .cw-chip")
    own = ask(ABOUT_IT, "06_answered_from_its_instructions")
    note("the lectures' way", press(window, "Lectures · Panopto", ".cw-from"))
    learned = ask(QUESTION, "07_answered_from_the_lectures_with_what_it_rests_on")
    worked = ask(WORKED, "07b_a_question_about_one_thing_in_the_lectures")
    may = got(window, "JSON.stringify(Object.fromEntries(window.noir.store.members(window.noir.store.all('spaces').find((one) => one.name === 'CIVE 310').id).map((who) => [who.name, window.noir.store.access(window.noir.store.all('spaces').find((one) => one.name === 'CIVE 310').id, who.id).map((one) => one.name)])))")
    (MADE / "answers-from-the-window.md").write_text(f"# {ABOUT_IT}\n\nAsked of Problem set 5's instructions, answered in {own['seconds']} s.\n\n{own['answer']}\n\n"
                                                     f"# {QUESTION}\n\nAsked of CIVE 310's lectures, answered in {learned['seconds']} s.\n\n{learned['answer']}\n\n"
                                                     f"# {WORKED}\n\nAsked of CIVE 310's lectures, answered in {worked['seconds']} s.\n\n{worked['answer']}\n", encoding="utf-8")
    check["5. questions"] = {"the engine": runtime, "the ways offered": ways, "from its instructions": own, "from the lectures": learned, "one thing in the lectures": worked, "who may read what": may,
                             "waiting for the user": got(window, "window.noir.store.attention().length"),
                             "holds": bool(runtime.get("connected")) and ways == ["Instructions", "Lectures · Panopto"]
                             and own["over"] == "over" and own["the task"] == {"about": "Problem set 5", "by": "Writer", "state": "done", "way": "text", "inTasks": False}
                             and "pdf" in own["answer"].lower() and "gradescope" in own["answer"].lower() and own["said before asking"] == ["Answers come from what you added here. Writer runs on this computer."]
                             and learned["over"] == "over" and learned["the task"] == {"about": "Problem set 5", "by": "Research Analyst", "state": "done", "way": "documents", "inTasks": False}
                             and all(word in learned["answer"].lower() for word in ("equalising", "fire", "emergency")) and any("Lecture 9" in one for one in learned["sources"])
                             and worked["over"] == "over" and "3,960" in worked["answer"] and any("Lecture 9" in one for one in worked["sources"])
                             and learned["said before asking"] == ["Answers come from Lectures · Panopto, with the sentence each rests on. Research Analyst runs on this computer."]
                             and may == {"Writer": ["Problem set 5 · instructions"], "Research Analyst": ["Lectures · Panopto"]}}

    # 6. Grades go up at Gradescope: told at the next check, on the page, on Home, and where to look; never a score
    play_asks("post")
    js(window, "(() => { const one = document.querySelector('.cw-source .icon-btn'); if (one) one.click(); return 'read again'; })()")
    toast = wait_for(window, "(() => { const one = document.getElementById('toast'); return one && !one.hidden && one.textContent.includes('posted') ? one.textContent : ''; })()", 40)
    time.sleep(0.5)
    picture(window, "08_grades_posted_said_at_the_check")
    note("Grades", press(window, "Grades", ".cw-filters"))
    graded = texts(window, ".cw-row")
    note("choose", choose(window, "Midterm 1"))
    exam = text(window, ".cw-detail")
    note("All", press(window, "All", ".cw-filters"))
    go(window, "home")
    wait_for(window, "document.querySelector('.due-grades') ? 'yes' : ''", 20)
    time.sleep(0.6)
    grades = text(window, ".due-grades")
    tiles = texts(window, ".due-tile")
    picture(window, "09_home_says_grades_were_posted")
    note("Open in Gradescope", press(window, "Open in Gradescope", ".due-grades"))
    everywhere = on_disk() + json.dumps(places.listing()) + (js(window, "document.documentElement.innerText") or "")
    check["6. grades"] = {"toast": toast, "the Grades filter": graded, "the exam, open": exam.split("\n")[:4], "Home": grades, "tiles": tiles, "links handed over": list(links_opened),
                          "scores found on Noir's side": [score for score in SCORES if score in everywhere],
                          "holds": toast == "Grades posted today in CIVE 310: Midterm 1 and Problem set 4."
                          and sorted(row.split(" | ")[0] for row in graded) == ["Midterm 1", "Problem set 4"] and "No date · Grade posted today" in exam and "Open in Gradescope" in exam
                          and grades.startswith("Grades posted today in CIVE 310: Midterm 1 and Problem set 4.") and tiles[2] == "Grades posted | 2" and links_opened == [f"{BASE}/courses/101"]
                          and not [score for score in SCORES if score in everywhere]}

    # 7. The user's own word for what a thing is: asked of the app, kept there, and taken back
    go(window, "coursework")
    note("choose", choose(window, "Attendance week 9"))
    js(window, "(() => { const one = document.querySelector('.cw-detail .cw-sort'); one.click(); return 'menu'; })()")
    time.sleep(0.5)
    menu = texts(window, ".menu .menu-item")
    picture(window, "10_what_sort_of_thing_it_is")
    js(window, "(() => { const one = [...document.querySelectorAll('.menu .menu-item')].find((b) => b.innerText.trim() === 'To hand in'); one.click(); return 'chosen'; })()")
    said = wait_for(window, "(() => { const one = document.querySelector('.cw-detail .cw-sort'); return one && one.innerText.trim() === 'To hand in' ? one.title : ''; })()", 15)
    sorts = dict(kept().get("marks", {}).get("sorts", {}))
    row = next((one for one in texts(window, ".cw-row") if one.startswith("Attendance week 9")), "")
    js(window, "(() => { const one = document.querySelector('.cw-detail .cw-sort'); one.click(); return 'menu'; })()")
    time.sleep(0.5)
    again = texts(window, ".menu .menu-item")
    js(window, "(() => { const one = [...document.querySelectorAll('.menu .menu-item')].find((b) => b.innerText.trim() === 'Go by its name again'); one.click(); return 'chosen'; })()")
    back = wait_for(window, "(() => { const one = document.querySelector('.cw-detail .cw-sort'); return one && one.innerText.trim() === 'Other' ? 'Other' : ''; })()", 15)
    check["7. its sort"] = {"the menu": menu, "after": said, "kept": sorts, "the row": row, "the menu then": again, "taken back": back, "kept after": kept().get("marks", {}),
                            "holds": menu == ["To hand in", "Exam", "Other"] and said == "You said what this is. Change it here." and list(sorts.values()) == ["hand_in"]
                            and row.startswith("Attendance week 9 | Due ") and again[-1] == "Go by its name again" and back == "Other" and "sorts" not in kept().get("marks", {})}
    note("choose", choose(window, "Quiz 3"))
    press(window, "Exam", ".cw-detail .cw-top")
    time.sleep(0.4)
    js(window, "(() => { const one = [...document.querySelectorAll('.menu .menu-item')].find((b) => b.innerText.trim() === 'Other'); one.click(); return 'chosen'; })()")
    wait_for(window, "(() => { const one = document.querySelector('.cw-detail .cw-sort'); return one && one.innerText.trim() === 'Other' ? 'Other' : ''; })()", 15)

    # 8. Nothing of a sign-in is in a file or on the page; nothing in a place was changed; no error on the page
    asked = play_asks()
    held = on_disk() + (js(window, "document.documentElement.innerHTML") or "")
    errors = got(window, "JSON.stringify(window.__errors || [])")
    posts = sorted({one["path"] for one in asked if one["method"] != "GET"})
    paths = sorted({one["path"] for one in asked})
    check["8. kept and asked"] = {"secrets found": [one[:12] for one in SECRETS() if one in held], "asked with something other than GET": posts, "errors on the page": errors, "in the password store": sorted(keys.held),
                                  "paths asked": paths,
                                  "holds": not [one for one in SECRETS() if one in held] and posts == [] and errors == []
                                  and sorted(keys.held) == ["canvas:link", "gradescope:session", "panopto:refresh", "panopto:secret"]}
    play_asks("clear")  # what the second window asks is counted from here
    (MADE / "keys.json").write_text(json.dumps(keys.held), encoding="utf-8")  # the play's own password store, for the second window: made-up values, in the play's temporary folder


# ---------------------------------------------------------------- the same folder, opened again


def again(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    go(window, "coursework")
    wait_for(window, "document.querySelector('.cw-row') ? 'yes' : ''", 30)
    until(lambda: bool((panopto_state().get("follows") or [{}])[0].get("checked")) and not (panopto_state().get("follows") or [{}])[0].get("busy"), 40)
    time.sleep(2.0)
    note("choose", choose(window, "Problem set 5"))
    time.sleep(0.6)
    detail = text(window, ".cw-detail")
    quiz = next((one for one in texts(window, ".cw-row") if one.startswith("Quiz 3")), "")
    picture(window, "11_opened_again_as_it_stood")
    asked = play_asks()
    files = sorted(file.name for file in lecture_folder().iterdir())
    errors = got(window, "JSON.stringify(window.__errors || [])")
    toasts = [one for one in [js(window, "(() => { const one = document.getElementById('toast'); return one && !one.hidden ? one.textContent : ''; })()")] if one]
    one_by_one = [one["path"] for one in asked if "/Panopto/api/v1/sessions/" in one["path"] or "GenerateSRT" in one["path"]]
    check["1. as it stood"] = {"the assignment": detail.split("\n")[:3], "the questions are there": QUESTION in detail and ABOUT_IT in detail, "an answer is there": "equalising" in detail.lower(), "the lectures": text(window, ".cw-lectures"),
                               "the user's word for Quiz 3": quiz, "files": files, "asked of Panopto at opening": sorted({f"{one['method']} {one['path']}" for one in asked if "/Panopto/" in one["path"]}),
                               "lectures asked for again": one_by_one, "toasts at opening": toasts, "errors on the page": errors,
                               "holds": "Problem set 5 · instructions" in detail and QUESTION in detail and ABOUT_IT in detail and "equalising" in detail.lower() and "Panopto: 3 lectures" in text(window, ".cw-lectures")
                               and quiz.startswith("Quiz 3 | Other | ") and len(files) == 3 and one_by_one == [] and errors == [] and not [one for one in toasts if "posted" in one]}
    go(window, "home")
    wait_for(window, "document.querySelector('.due-summary') ? 'yes' : ''", 20)
    time.sleep(0.6)
    summary = text(window, ".due-summary")
    picture(window, "12_home_opened_again")
    everywhere = on_disk() + json.dumps(places.listing()) + (js(window, "document.documentElement.innerText") or "")
    check["2. Home again"] = {"summary": summary, "scores found on Noir's side": [score for score in SCORES if score in everywhere],
                              "holds": "Grades posted" in summary and not [score for score in SCORES if score in everywhere]}


# ---------------------------------------------------------------- the window


class Played(workspace.Bridge):
    def open_link(self, link):  # written down, not opened: the play opens nothing in the browser
        links_opened.append(link)
        return True


class SignedIn:
    """Gradescope's sign-in window, played: it reaches the account page holding the made-up sign-in, as the real one does
    once the user has signed in (the real window is played in evals/school/gradescope-check)."""

    def __init__(self, name, address, on_page, on_closed):
        self.on_page = on_page

    def close(self):
        pass

    def show(self):
        pass


windows = []


def opener(name, address, on_page, on_closed):
    windows.append(SignedIn(name, address, on_page, on_closed))
    return windows[-1]


keys = MemoryKeys()
if PART == "again":
    keys.held.update(json.loads((MADE / "keys.json").read_text(encoding="utf-8")))
places = Connections(keys=keys, opener=opener)
if PART == "first":
    connected = {"canvas": places.connect("canvas", "feed", {"link": f"{BASE}{FEED}"})}
    connected["gradescope"] = places.connect("gradescope", "check", {"address": BASE, "agreed": True})
    windows[-1].on_page(f"{BASE}/account", lambda: [{"name": "_gradescope_session", "value": SESSION, "domain": "127.0.0.1"}])
    began = places.connect("panopto", "client", {"address": BASE, "client": CLIENT_ID, "secret": CLIENT_SECRET})
    state = parse_qs(urlsplit(began.get("open", "")).query).get("state", [""])[0]
    with urllib.request.urlopen(f"http://127.0.0.1:{BACK}/redirect?code={CODE}&state={state}", timeout=10) as came_back:  # what the user's browser does after Panopto's own sign-in
        came_back.read()
    until(lambda: panopto_state()["connected"], 15)
    report["connected before the window opened"] = {name: {"ok": one.get("ok"), "found": one.get("found")} for name, one in connected.items()} | {
        "panopto": panopto_state()["connected"], "gradescope read": next(one for one in places.listing()["connections"] if one["key"] == "gradescope")["state"].get("found")}
bridge = Played(SavedWorkspace(saved_path()), connections=places)
bridge._runtime = Runtime(bridge._tell)
places.watch(bridge._told_places)


def play(window):
    try:
        {"first": first, "again": again}[PART](window)
        report["ran to its end"] = True
        report["every check holds"] = all(one.get("holds") for one in report["checks"].values())
        report["links opened"] = links_opened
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
