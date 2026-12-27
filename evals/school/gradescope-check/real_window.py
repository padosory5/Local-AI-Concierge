"""Gradescope checked for the user, in the real window (21 December 2026): the card with its two ways,
the sheet that says everything first, the sign-in on the place's own page in a window Noir opens, the
sign-in kept in the password store only, each course with which of the user's courses it is, what is
new on Home, a sign-in the place ends, a check the place turns away, and signing out.

The real window, the real bridge, the real sign-in window and Noir's real Connections, on a temporary
data folder. Gradescope is played by a stand-in on this computer only (127.0.0.1): made-up courses and
assignments dated around the moment of the play, behind a made-up sign-in page whose password is
written in this file. Canvas's calendar link is played by the same stand-in and is connected before the
window opens. Nothing reaches the internet or the real Gradescope; no real account, password or sign-in
is anywhere in it. The computer's real password store is never touched: the play's is memory
(MemoryKeys), and the second window is given what the first one held. No model is asked anything.

    python real_window.py            # plays both windows, one after the other, and writes real_window.json

The page's own buttons are pressed and its own boxes filled by script, and the made-up password is put
into the stand-in's own page by script; no real mouse or keys. Pictures are asked of each window itself
(PrintWindow), never taken of the screen. The pictures and the record are put here only when both
windows played to the end with every check holding.
"""
import ctypes
import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FEED = "/feeds/calendars/user_madeUpForThePlay7731.ics"  # the link is a secret: whoever holds it reads the calendar
PASSWORD = "made-up-password-for-the-play"  # the stand-in's own: typed into its page by the play, and never to be found on Noir's side
EMAIL = "student@school.test"
PARTS = ("first", "again", "closing")

if len(sys.argv) < 4:
    # The parent: a data folder and a port of its own, then the three windows, each in a program of its own.
    import shutil
    import socket

    home = tempfile.mkdtemp(prefix="noir-gradescope-check-")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    made = Path(tempfile.mkdtemp(prefix="noir-gradescope-check-made-"))
    report = {"home": home, "the stand-in": f"http://127.0.0.1:{port}"}
    for part in PARTS:
        done = subprocess.run([sys.executable, __file__, part, home, str(port), str(made)], capture_output=True, text=True, encoding="utf-8", timeout=900)
        found = made / f"real_window_{part}.json"
        report[part] = json.loads(found.read_text(encoding="utf-8")) if found.exists() else {"error": done.stderr[-3000:]}
        if found.exists():
            found.unlink()
        if done.returncode or report[part].get("error") or not report[part].get("every check holds"):
            report[part]["stderr"] = done.stderr[-3000:]
            break
    # Whole only with every picture kept too: one left out would leave an earlier play's in its place.
    whole = all(report.get(part, {}).get("every check holds") and all(one.get("kept") for one in report[part].get("pictures", {}).values()) for part in PARTS)
    if whole:  # only a play that went to its end takes the place of what is here
        for file in sorted(made.glob("*.png")):
            shutil.copyfile(file, HERE / file.name)
        (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    (made / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")  # this play's own, whole or not, beside what it made
    for part in PARTS:
        told = report.get(part, {})
        print(part, {name: one.get("holds") for name, one in told.get("checks", {}).items()}, {name: one.get("kept") for name, one in told.get("pictures", {}).items()},
              told.get("error", ""), (told.get("trace") or told.get("stderr") or "")[-2500:])
    print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {made}")
    sys.exit(0 if whole else 1)

PART, HOME, PORT, MADE = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.connections import Connections, MemoryKeys, connections_path, gradescope  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

BASE = f"http://127.0.0.1:{PORT}"
OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)
report = {"part": PART, "steps": [], "pictures": {}, "checks": {}}
q = json.dumps

# ------------------------------------------------------------ the stand-in: a made-up Gradescope, and Canvas's calendar

NOW = datetime.now().astimezone()
TODAY = NOW.date()
SITE_FILE = MADE / "site.json"  # what the stand-in holds from one window to the next: the sign-ins it gave, and what was posted
site = {"sessions": [], "posted": False, "turn away": False, "elsewhere": False, "asked": [], "wrong": 0}
if SITE_FILE.exists():
    site.update(json.loads(SITE_FILE.read_text(encoding="utf-8")))
    site["asked"], site["turn away"], site["elsewhere"] = [], False, False


def keep_site():
    SITE_FILE.write_text(json.dumps({"sessions": site["sessions"], "posted": site["posted"]}), encoding="utf-8")


def stamp(days, hour=23, minute=59):
    """A moment as Gradescope's own markup writes it, on this computer's clock."""
    day = TODAY + timedelta(days=days)
    return datetime(day.year, day.month, day.day, hour, minute).astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def assignment(name, days, status="No Submission", hour=23, minute=59, handed=False, dated=True):
    head = f'<a href="/courses/101/assignments/5/submissions/900">{name}</a>' if handed else f'<button class="js-submitAssignment" type="button">{name}</button>'
    chart = (f'<div class="submissionTimeChart"><time class="submissionTimeChart--releaseDate" datetime="{stamp(days - 7, 9, 0)}">released</time>'
             f'<time class="submissionTimeChart--dueDate" datetime="{stamp(days, hour, minute)}">due</time></div>') if dated else ""
    return f'<tr role="row"><th scope="row" class="table--primaryLink">{head}</th><td class="submissionStatus"><div class="submissionStatus--text">{status}</div></td><td>{chart}</td></tr>'


def course_page(ident):
    rows = {"101": [assignment("Lab report 3", 2), assignment("Pre-lab questions 4", 1, hour=17, minute=0), assignment("Field notes", 5, "Submitted", handed=True),
                    assignment("Quiz 5", 3, "8.0 / 10.0", handed=True), assignment("Reading for week 9", 0, dated=False)],
            "102": [assignment("Problem set 9", 0), assignment("Problem set 10", 6)] + ([assignment("Problem set 11", 4)] if site["posted"] else [])}[ident]
    return ('<html><head><title>A made-up course</title></head><body><nav><a href="/account">Courses</a> <a href="/logout">Log Out</a></nav><h1>Assignments</h1>'
            '<table id="assignments-student-table"><thead><tr><th>Name</th><th>Status</th><th>Released</th><th>Due</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"
            # The table of the dialog a file is handed in through, as the open-source reader says a course's page has one
            # after its list: none of its rows is an assignment, or a row of the list Noir couldn't read.
            '<div class="dropzonePreview"><table class="dropzonePreview--table"><thead><tr class="dropzonePreview--fileNameHeader" role="row"><th>Name</th><th>Size</th></tr></thead>'
            '<tbody><tr role="row"><td>a made-up file.pdf</td><td>12 KB</td></tr></tbody></table></div></body></html>')


def box(ident, short, full, count):
    return (f'<a class="courseBox" href="/courses/{ident}"><h3 class="courseBox--shortname">{short}</h3><div class="courseBox--name">{full}</div>'
            f'<div class="courseBox--assignments">{count} assignments</div></a>')


def account_page():
    return ('<html><head><title>Your Courses (made up)</title></head><body style="font-family: sans-serif; margin: 32px"><nav><a href="/logout">Log Out</a></nav><div id="account-show">'
            '<h1 class="pageHeading">Your Courses</h1><div class="courseList"><div class="courseList--term">Fall 2026</div><div class="courseList--coursesForTerm">'
            + box("101", "BIO 201", "Introductory Biology", 5) + box("102", "MATH 240", "Linear Algebra", 3 if site["posted"] else 2) + "</div></div></div></body></html>")


# What Gradescope might show in a course's place, signed in: a page with no list of assignments on it.
ELSEWHERE = ('<html><head><title>Before you go on (made up)</title></head><body><nav><a href="/account">Courses</a> <a href="/logout">Log Out</a></nav>'
             "<h1>Before you go on</h1><p>Please read the new terms for this course.</p></body></html>")
LOGIN = ('<html><head><title>Log In (made up)</title></head><body style="font-family: sans-serif; margin: 40px; background: #fff; color: #222">'
         "<h1>Log In</h1><p>A made-up Gradescope on this computer, for the play. No real account is anywhere near it.</p>"
         '<form id="login" action="/login" method="post"><p><label>Email<br><input id="email" name="email" type="email" size="32"></label></p>'
         '<p><label>Password<br><input id="password" name="password" type="password" size="32"></label></p><p><button type="submit">Log In</button></p></form>{said}</body></html>')
PERSON = "<html><head><title>Just a moment...</title></head><body><h1>Verify you are human</h1><p>A made-up check, for the play.</p></body></html>"


def on(days, hour=None, minute=0):
    day = TODAY + timedelta(days=days)
    if hour is None:
        return f"DTSTART;VALUE=DATE:{day:%Y%m%d}"
    return f"DTSTART:{datetime(day.year, day.month, day.day, hour, minute).astimezone().astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"


def event(uid, title, course, when):
    return f"BEGIN:VEVENT\r\nUID:{uid}\r\n{when}\r\nSUMMARY:{title} [{course}]\r\nEND:VEVENT\r\n"


CALENDAR = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//made up for the play//EN\r\n"
            + event("event-assignment-1", "Lab report 3", "BIO 201", on(2))  # Gradescope has it on the same day: one row
            + event("event-assignment-2", "Problem set 9", "Math for engineers", on(0))  # the same course, written otherwise: asked about
            + event("event-assignment-3", "Essay draft", "ENGL 110", on(3)) + "END:VCALENDAR\r\n")


class StandIn(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _who(self):
        # Noir's check says what it is; the calendar link is read by Canvas's own reader; anything else here is the sign-in window's page.
        if urlsplit(self.path).path == FEED:
            return "Noir's calendar read"
        return "Noir's check" if "NoirAgents" in self.headers.get("User-Agent", "") else "the sign-in window"

    def _signed(self):
        held = SimpleCookie(self.headers.get("Cookie", ""))
        return "_gradescope_session" in held and held["_gradescope_session"].value in site["sessions"]

    def _note(self, method, path, **more):
        # What was asked, and by whom. Of what came with it only the cookies' names are written down: never a value, and never what was typed.
        names = sorted(SimpleCookie(self.headers.get("Cookie", "")).keys())
        site["asked"].append({"method": method, "path": "the calendar link" if path == FEED else path, "by": self._who(), "signed in": self._signed(), "cookies": names, **more})

    def _send(self, code, body="", kind="text/html; charset=utf-8", headers=()):
        raw = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        path = urlsplit(self.path).path
        self._note("GET", path)
        if path == FEED:
            return self._send(200, CALENDAR, "text/calendar; charset=utf-8")
        if path == "/favicon.ico":  # a browser asks for it by itself
            return self._send(404, "")
        if path == "/login":
            return self._send(302, headers=[("Location", "/account")]) if self._signed() else self._send(200, LOGIN.replace("{said}", "<p>That password was not right.</p>" if "wrong" in self.path else ""))
        if site["turn away"] and self._who() == "Noir's check":
            return self._send(200, PERSON)
        if not self._signed():
            return self._send(302, headers=[("Location", "/login")])
        if path in ("/", "/account"):
            return self._send(200, account_page())
        if path == "/courses/102" and site["elsewhere"]:
            return self._send(200, ELSEWHERE)
        if path in ("/courses/101", "/courses/102"):
            return self._send(200, course_page(path.rsplit("/", 1)[1]))
        return self._send(404, "<html><body>Page not found</body></html>")

    def do_POST(self):
        path = urlsplit(self.path).path
        typed = parse_qs(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8", "replace"))
        right = path == "/login" and typed.get("password") == [PASSWORD]
        self._note("POST", path, **({"a password was typed": True, "it was the made-up one": right} if path == "/login" else {}))
        if path != "/login" or self._who() != "the sign-in window":
            return self._send(405)  # nothing at the place is ever changed by Noir: a request that would is written down, and refused
        if not right:
            site["wrong"] += 1
            return self._send(302, headers=[("Location", "/login?wrong=1")])
        session = f"madeupsession{secrets.token_hex(12)}"
        site["sessions"].append(session)
        keep_site()
        # As a site gives a sign-in: a cookie no page script can read, and beside it a tracker's, which is nobody's sign-in.
        return self._send(302, headers=[("Location", "/account"), ("Set-Cookie", f"_gradescope_session={session}; Path=/; HttpOnly; SameSite=Lax"),
                                        ("Set-Cookie", "_ga=GA1.1.madeup.tracker; Path=/; SameSite=Lax"), ("Set-Cookie", "_clck=madeup.other.tracker; Path=/; SameSite=Lax"),
                                        ("Set-Cookie", "cf_clearance=madeup-passed-a-check; Path=/; SameSite=Lax")])


server = ThreadingHTTPServer(("127.0.0.1", PORT), StandIn)
threading.Thread(target=server.serve_forever, daemon=True).start()


def by_noir():
    return [one for one in site["asked"] if one["by"] == "Noir's check"]


def by_the_window():
    return [one for one in site["asked"] if one["by"] == "the sign-in window"]


# ------------------------------------------------------------ reading and pressing the page

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason)));"
PRESS = """(() => { const box = %s ? document.querySelector(%s) : document; if (!box) return 'no such place'; const one = [...box.querySelectorAll('button')].find((x) => x.innerText.trim() === %s && !x.disabled); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""
TEXT = "(() => { const t = %s; return JSON.stringify([...document.querySelectorAll(%s)].map((n) => t(n))); })()" % (T, "%s")
TOAST = "(() => { const box = document.getElementById('toast'); return box && !box.hidden ? box.innerText.trim() : ''; })()"
CARD = """JSON.stringify((() => { const card = [...document.querySelectorAll('.conn')].find((c) => c.querySelector('h2') && c.querySelector('h2').innerText.trim() === %s); if (!card) return null;
  const t = (n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '');
  return { status: t(card.querySelector('.status')), facts: [...card.querySelectorAll('.fact:not(.conn-list)')].map((f) => [t(f.querySelector('.fact-label')), t(f.querySelector('.fact-value'))]),
    quiet: [...card.querySelectorAll('p.part-quiet')].map(t), notices: [...card.querySelectorAll('.notice')].map(t), buttons: [...card.querySelectorAll('button')].map((b) => b.innerText.trim()),
    ways: [...card.querySelectorAll('.conn-way-name')].map(t),
    lists: [...card.querySelectorAll('.conn-list')].map((l) => ({ name: t(l.querySelector('.fact-label')), said: t(l.querySelector('.fact-value')), value: l.querySelector('select') ? l.querySelector('select').value : null,
      options: l.querySelector('select') ? [...l.querySelectorAll('option')].map((o) => o.textContent) : null })) }; })())"""
CHOOSE = """(() => { const card = [...document.querySelectorAll('.conn')].find((c) => c.querySelector('h2') && c.querySelector('h2').innerText.trim() === %s);
  const line = card && [...card.querySelectorAll('.conn-list')].find((l) => l.querySelector('.fact-label').innerText.trim() === %s); const s = line && line.querySelector('select'); if (!s) return 'no such choice';
  s.value = %s; s.dispatchEvent(new Event('change', { bubbles: true })); return s.value; })()"""
ROW_PRESS = """(() => { const row = [...document.querySelectorAll(%s)].find((r) => r.querySelector('.due-title') && r.querySelector('.due-title').innerText.startsWith(%s)); if (!row) return 'no such row';
  const one = %s === 'tick' ? row.querySelector('.due-tick') : [...row.querySelectorAll('button')].find((b) => b.innerText.trim() === %s && !b.disabled); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""
ROWS = """JSON.stringify([...document.querySelectorAll(%s)].map((r) => ({ title: (r.querySelector('.due-title') || {}).firstChild ? r.querySelector('.due-title').firstChild.textContent.trim() : '',
  tags: [...r.querySelectorAll('.due-tag')].map((t) => t.innerText.trim()), sub: r.querySelector('.due-sub') ? r.querySelector('.due-sub').innerText.trim() : '',
  tick: r.querySelector('.due-tick') ? r.querySelector('.due-tick').getAttribute('aria-pressed') : null, buttons: [...r.querySelectorAll('button:not(.due-tick)')].map((b) => b.innerText.trim()) })))"""
SHEET = """JSON.stringify((() => { const d = document.querySelector('#layer .dialog'); if (!d) return null; const t = (n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '');
  return { title: t(d.querySelector('h2')), facts: [...d.querySelectorAll('.fact')].map((f) => [t(f.querySelector('.fact-label')), t(f.querySelector('.fact-value'))]), warning: t(d.querySelector('.conn-weigh')),
    agree: t(d.querySelector('.check-line')), ticked: (d.querySelector('input[type=checkbox]') || {}).checked, address: (d.querySelector('input:not([type=checkbox])') || {}).value,
    said: [...d.querySelectorAll('p.part-quiet.bad')].filter((p) => !p.hidden).map(t), buttons: [...d.querySelectorAll('.dialog-foot button')].map((b) => b.innerText.trim()) }; })())"""

closed = threading.Event()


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


def until(test, seconds=25):
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(0.2)
    return False


def text(window, selector):
    return got(window, TEXT % q(selector))


def card(window, name="Gradescope"):
    return got(window, CARD % q(name))


def rows(window, where=".panel.due"):
    return got(window, ROWS % q(f"{where} .due-row"))


def press(window, label, where=""):
    out = js(window, PRESS % (q(where), q(where), q(label)))
    time.sleep(0.6)
    return out


def on_row(window, title, label, where=".panel.due"):
    out = js(window, ROW_PRESS % (q(f"{where} .due-row"), q(title), q(label), q(label)))
    time.sleep(0.8)
    return out


def note(what, seen):
    report["steps"].append({"what": what, "seen": seen})
    return seen


def go(window, where):
    js(window, f"window.noir.app.go({q(where)})")
    time.sleep(0.8)


def scroll_to(window, selector):
    js(window, f"(() => {{ const one = document.querySelector({q(selector)}); if (one) one.scrollIntoView({{ block: 'start' }}); }})()")
    time.sleep(0.4)


def card_in_view(window):
    js(window, "(() => { const card = [...document.querySelectorAll('.conn')].find((c) => c.querySelector('h2') && c.querySelector('h2').innerText.trim() === 'Gradescope'); if (card) card.scrollIntoView({ block: 'start' }); })()")
    time.sleep(0.4)


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name, kind="page"):
    """A window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Noir's window is kept
    only when it is in the page's own colours (dark all over behind a dialog); the sign-in window, whose page is the
    stand-in's, when it is that page's white."""
    user, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    for call, takes, gives in ((user.GetWindowDC, [wintypes.HWND], wintypes.HDC), (gdi.CreateCompatibleDC, [wintypes.HDC], wintypes.HDC),
                               (gdi.CreateCompatibleBitmap, [wintypes.HDC, ctypes.c_int, ctypes.c_int], wintypes.HBITMAP),
                               (gdi.SelectObject, [wintypes.HDC, wintypes.HGDIOBJ], wintypes.HGDIOBJ), (user.PrintWindow, [wintypes.HWND, wintypes.HDC, wintypes.UINT], wintypes.BOOL),
                               (gdi.GetDIBits, [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT], ctypes.c_int),
                               (gdi.DeleteObject, [wintypes.HGDIOBJ], wintypes.BOOL), (gdi.DeleteDC, [wintypes.HDC], wintypes.BOOL),
                               (user.ReleaseDC, [wintypes.HWND, wintypes.HDC], ctypes.c_int)):
        call.argtypes, call.restype = takes, gives
    least = (400, 500) if kind == "theirs" else (800, 500)
    handle = window.native.Handle.ToInt64()
    rect = wintypes.RECT()
    for _ in range(50):  # taken the moment a window opens, a picture is its title bar alone: it waits for the window's size
        user.GetWindowRect(handle, ctypes.byref(rect))
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if width >= least[0] and height >= least[1]:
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
    white = sum(1 for dot in dots if min(dot) > 235) / len(dots)
    keep = bool(drawn) and width >= least[0] and height >= least[1] and (white > 0.5 if kind == "theirs" else own > 0.5 or (kind == "dimmed" and dark > 0.85))
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "share in the page's own colours": round(own, 2), "share that is dark": round(dark, 2), "share that is white": round(white, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")


def title_of(window):
    """The window's own title, asked of Windows: what the user reads on it."""
    user = ctypes.windll.user32
    user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    held = ctypes.create_unicode_buffer(512)
    user.GetWindowTextW(window.native.Handle.ToInt64(), held, 512)
    return held.value


def sign_in_windows(main):
    return [one for one in webview.windows if one is not main]


def kept():
    path = connections_path()
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def anywhere(*secret):
    """The files of Noir's folder that hold any of these: a sign-in is kept in the password store and nowhere else."""
    found = []
    for path in sorted(HOME.rglob("*")):
        if path.is_file():
            raw = path.read_bytes()
            found += [str(path.relative_to(HOME)) for one in secret if one and one.encode("utf-8") in raw]
    return found


def on_the_page(window, *secret):
    drawn = js(window, "document.documentElement.innerHTML + JSON.stringify(window.noir.connections.told())")
    return [one[:6] + "…" for one in secret if one and one in drawn]


def titled(drawn, title):
    return [one for one in drawn if one["title"] == title]


def sign_in_there(signin, password):
    """The stand-in's own form, filled and sent in its own window. Noir's side takes no part in it."""
    return signin.evaluate_js("(() => { document.getElementById('email').value = %s; document.getElementById('password').value = %s; document.getElementById('login').submit(); return 'sent'; })()" % (q(EMAIL), q(password)))


def check_now(window):
    go(window, "connections")
    wait_for(window, "document.querySelector('.conn') ? 'yes' : ''", 15)
    before = len(by_noir())
    seen = press(window, "Check now")  # only a place that is checked for the user has this button
    until(lambda: len(by_noir()) > before, 15)
    time.sleep(1.5)
    return seen


# ------------------------------------------------------------ the first window


def first(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.5)

    # 1. Nothing connected: each way with what it does, and nothing asked of Gradescope
    go(window, "connections")
    wait_for(window, "document.querySelectorAll('.conn').length >= 3 ? 'yes' : ''", 20)
    card_in_view(window)
    offered = card(window)
    picture(window, "1_the_card_with_both_ways")
    check["1. both ways offered"] = {"card": offered, "asked of Gradescope": by_noir() + by_the_window(),
                                     "holds": offered["status"] == "Not connected" and offered["ways"] == ["Check it for me", "Pasted list"] and offered["buttons"] == ["Sign in to Gradescope", "Paste a course's list"]
                                     and any("terms don't allow" in one for one in offered["quiet"]) and by_noir() == [] and by_the_window() == []}

    # 2. The sheet says everything first, and nothing opens until the box is ticked
    note("Sign in to Gradescope", press(window, "Sign in to Gradescope"))
    wait_for(window, "document.querySelector('#layer .dialog .check-line') ? 'yes' : ''", 10)
    sheet = got(window, SHEET)
    picture(window, "2_the_sheet_before_anything_opens", "dimmed")
    note("Open Gradescope's sign-in, the box not ticked", press(window, "Open Gradescope's sign-in", "#layer .dialog"))
    time.sleep(0.8)
    unticked = got(window, SHEET)
    consent = gradescope.CONSENT
    check["2. the sheet, and no tick"] = {"sheet": sheet, "said without the tick": unticked["said"], "windows": len(webview.windows), "asked of Gradescope": by_noir() + by_the_window(),
                                          "holds": sheet["title"] == consent.title and sheet["facts"] == [list(pair) for pair in consent.told] and sheet["warning"] == consent.warning
                                          and sheet["agree"] == consent.agree and sheet["ticked"] is False and sheet["address"] == gradescope.SITE and sheet["buttons"] == ["Cancel", consent.go]
                                          and unticked["said"] == ["Tick the box first: nothing opens until you have."] and len(webview.windows) == 1 and by_noir() == [] and by_the_window() == []
                                          and not connections_path().read_text(encoding="utf-8").count("gradescope")}

    # 3. Ticked: Gradescope's own sign-in page opens in a window whose title shows the address; the card waits; nothing is kept
    note("the stand-in's address, in Which Gradescope", js(window, "(() => { const box = document.querySelector('#layer .dialog input:not([type=checkbox])'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); return box.value; })()" % q(BASE)))
    note("tick the box", js(window, "(() => { const box = document.querySelector('#layer .dialog input[type=checkbox]'); box.click(); return box.checked; })()"))
    note("Open Gradescope's sign-in", press(window, "Open Gradescope's sign-in", "#layer .dialog"))
    opened = until(lambda: len(sign_in_windows(window)) == 1 and any(one["path"] == "/login" for one in by_the_window()), 25)
    time.sleep(1.5)
    (signin,) = sign_in_windows(window) if opened else (None,)
    title = title_of(signin) if signin else ""
    toast = js(window, TOAST)
    card_in_view(window)
    waiting = card(window)
    picture(window, "3_the_card_waits")
    if signin:
        picture(signin, "4_gradescopes_own_page_in_a_window_of_its_own", "theirs")
    check["3. the sign-in window"] = {"opened": opened, "its title": title, "toast": toast, "card": waiting, "asked by the window": by_the_window(), "asked by Noir": by_noir(), "kept": sorted(keys.held),
                                      "sheet closed": not js(window, "document.querySelector('#layer .dialog') ? 'open' : ''"),
                                      "holds": opened and title == f"Gradescope's own page · {BASE}/login" and waiting["status"] == "Waiting for your sign-in"
                                      and waiting["buttons"] == ["Show the sign-in window", "Stop waiting"] and waiting["notices"] == [f"{consent.waiting} Nothing is kept until you have."]
                                      and toast == "Sign in on Gradescope's own page, in the window that opened." and by_noir() == [] and sorted(keys.held) == ["canvas:link"]
                                      and "gradescope" not in kept().get("connections", {}) and by_the_window()[0]["path"] == "/login"
                                      and all(one["method"] == "GET" and one["path"] in ("/login", "/favicon.ico") and not one["signed in"] and one["cookies"] == [] for one in by_the_window())
                                      and not js(window, "document.querySelector('#layer .dialog') ? 'open' : ''")}

    # 4. A wrong password: Gradescope's page says so, Noir goes on waiting, asks Gradescope nothing and keeps nothing
    note("a wrong made-up password, typed into the stand-in's page", sign_in_there(signin, "not-the-made-up-one"))
    until(lambda: site["wrong"] == 1 and sum(1 for one in by_the_window() if one["path"] == "/login" and one["method"] == "GET") >= 2, 15)
    time.sleep(1.5)
    wrong_title = title_of(signin)
    still = card(window)
    check["4. a wrong password"] = {"its title": wrong_title, "card": still["status"], "asked by Noir": by_noir(), "kept": sorted(keys.held), "windows": len(webview.windows),
                                    "holds": site["wrong"] == 1 and still["status"] == "Waiting for your sign-in" and by_noir() == [] and sorted(keys.held) == ["canvas:link"]
                                    and len(webview.windows) == 2 and wrong_title == f"Gradescope's own page · {BASE}/login"}  # the address, and nothing that was asked of it

    # 5. Signed in on its page: the sign-in is kept in the password store only, the window closes by itself, and the courses are read at once
    note("the made-up password, typed into the stand-in's page", sign_in_there(signin, PASSWORD))
    connected = until(lambda: "gradescope:session" in keys.held and len(sign_in_windows(window)) == 0, 30)
    wait_for(window, "(() => { const c = [...document.querySelectorAll('.conn')].find((c) => c.querySelector('h2').innerText.trim() === 'Gradescope'); return c && c.querySelector('.status').innerText.trim() === 'Checking for you' ? 'yes' : ''; })()", 20)
    time.sleep(1.0)
    session = site["sessions"][-1] if site["sessions"] else ""
    held = json.loads(keys.held.get("gradescope:session", "{}"))
    toast = js(window, TOAST)
    card_in_view(window)
    checking = card(window)
    picture(window, "5_checking_for_you_with_each_course")
    saved = kept().get("connections", {}).get("gradescope", {})
    asked = by_noir()
    check["5. signed in"] = {"connected": connected, "toast": toast, "card": checking, "what the password store holds for it": sorted(held), "asked by Noir": asked,
                             "the sign-in in a file": anywhere(session), "the password in a file": anywhere(PASSWORD), "on the page": on_the_page(window, session, PASSWORD),
                             "the password in the password store": [name for name, value in keys.held.items() if PASSWORD in value], "windows": len(webview.windows), "kept on disk": sorted(saved),
                             "holds": connected and bool(session) and held == {"_gradescope_session": session}  # only the sign-in: no tracker's cookie, and not the one that says a check was passed
                             and toast == "Gradescope is connected." and checking["status"] == "Checking for you" and checking["buttons"] == ["Check now", "Paste a list instead", "Sign out"]
                             and checking["facts"][0][0] == "Connected by" and checking["facts"][0][1].startswith("Check it for me · 127.0.0.1") and "next check about" in checking["facts"][3][1] and "2 courses, 6 assignments" in checking["facts"][3][1]
                             and [(one["name"], one["said"], one["value"]) for one in checking["lists"]] == [("BIO 201", "4 assignments · 1 with no due date", "BIO 201"), ("MATH 240", "2 assignments", "\u0000ask")]
                             and anywhere(session) == [] and anywhere(PASSWORD) == [] and on_the_page(window, session, PASSWORD) == [] and not any(PASSWORD in value for value in keys.held.values())
                             and [(one["method"], one["path"]) for one in asked] == [("GET", "/account"), ("GET", "/account"), ("GET", "/courses/101"), ("GET", "/courses/102")]
                             and all(one["signed in"] and one["cookies"] == ["_gradescope_session"] for one in asked) and len(webview.windows) == 1
                             and saved.get("values") == {"address": BASE} and bool(saved.get("agreed")) and "session" not in json.dumps(saved)}

    # 6. Which of the user's courses each is: the one nothing names alike is asked about, and its thing is then one row
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due .due-row') ? 'yes' : ''", 20)
    before = titled(rows(window), "Problem set 9")
    go(window, "connections")
    wait_for(window, "document.querySelector('.conn .conn-goes select') ? 'yes' : ''", 15)
    note("MATH 240 is Math for engineers", js(window, CHOOSE % (q("Gradescope"), q("MATH 240"), q("Math for engineers"))))
    wait_for(window, "(() => { const s = [...document.querySelectorAll('.conn .conn-goes select')][1]; return s && s.value === 'Math for engineers' ? 'yes' : ''; })()", 10)
    time.sleep(0.6)
    card_in_view(window)
    matched = card(window)
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due .due-row') ? 'yes' : ''", 20)
    scroll_to(window, ".panel.due")
    drawn = rows(window)
    summary = text(window, ".panel.due .due-summary > div")
    picture(window, "6_home_with_both_places_each_thing_once")
    lab, nine, pre, quiz = (titled(drawn, name) for name in ("Lab report 3", "Problem set 9", "Pre-lab questions 4", "Quiz 5"))
    check["6. the courses, and Home"] = {"Problem set 9 before": before, "card": matched["lists"], "summary": summary, "rows": drawn, "kept": kept().get("connections", {}).get("gradescope", {}).get("goes"),
                                         "holds": len(before) == 2 and [(one["name"], one["value"]) for one in matched["lists"]] == [("BIO 201", "BIO 201"), ("MATH 240", "Math for engineers")]
                                         and len(nine) == 1 and "Canvas · Gradescope" in nine[0]["tags"] and "Not handed in" in nine[0]["tags"]
                                         and len(lab) == 1 and "Canvas · Gradescope" in lab[0]["tags"] and len(pre) == 1 and pre[0]["tags"][-1] == "Gradescope" and pre[0]["tick"] == "false"
                                         and len(quiz) == 1 and "Handed in" in quiz[0]["tags"] and quiz[0]["tick"] is None and "Open" in quiz[0]["buttons"]
                                         and not any("New" in one["tags"] for one in drawn) and not summary[1].startswith("New")
                                         and kept()["connections"]["gradescope"]["goes"] == {"102": {"course": "Math for engineers", "of": "canvas"}}}

    # 7. Done is the user's own word on a thing Gradescope says is not handed in; Open leads to the course's page, never a submission
    note("tick Pre-lab questions 4", on_row(window, "Pre-lab questions 4", "tick"))
    note("Open Quiz 5", on_row(window, "Quiz 5", "Open"))
    ticked = titled(rows(window), "Pre-lab questions 4")
    check["7. a tick, and Open"] = {"row": ticked, "links opened": list(links_opened), "marks": kept().get("marks", {}).get("done"),
                                    "holds": ticked and ticked[0]["tick"] == "true" and "Done" in ticked[0]["tags"] and links_opened == [f"{BASE}/courses/101"]
                                    and list(kept()["marks"]["done"]) == ["gradescope:bio201:pre lab questions 4"]}

    # 8. Something is posted: at the next check it is new, said first on Home and marked on its row
    site["posted"] = True
    keep_site()
    note("Check now", check_now(window))
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due .due-tag.new') ? 'yes' : ''", 20)
    scroll_to(window, ".panel.due")
    summary = text(window, ".panel.due .due-summary > div")
    eleven = titled(rows(window), "Problem set 11")
    picture(window, "7_new_on_gradescope_said_first")
    news = [one for one in rows(window) if "New" in one["tags"]]
    check["8. what is new"] = {"summary": summary, "row": eleven, "rows marked new": [one["title"] for one in news],
                               "holds": summary[1].startswith("New on Gradescope since yesterday: Problem set 11. ") and len(eleven) == 1 and eleven[0]["tags"][0] == "New"
                               and "first seen today" in eleven[0]["sub"] and eleven[0]["sub"].startswith("Math for engineers") and [one["title"] for one in news] == ["Problem set 11"]}

    # 8b. Gradescope shows something else in one course's place: that course's line says so and its things stay, never "nothing is due"
    site["elsewhere"] = True
    note("Check now", check_now(window))
    card_in_view(window)
    partly = card(window)
    picture(window, "7b_one_course_could_not_be_read")
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due') ? 'yes' : ''", 15)
    still = [one["title"] for one in rows(window) if one["title"].startswith("Problem set")]
    site["elsewhere"] = False
    note("Check now", check_now(window))
    card_in_view(window)
    whole = card(window)
    check["8b. a course's page that is something else"] = {"card": partly, "its things still listed": still, "card after": whole["lists"],
                                                           "holds": partly["status"] == "Checking for you" and partly["notices"] == []
                                                           and [(one["name"], one["said"]) for one in partly["lists"]] == [("BIO 201", "4 assignments · 1 with no due date"), ("MATH 240", "3 assignments · couldn't be read this time")]
                                                           and sorted(still) == ["Problem set 10", "Problem set 11", "Problem set 9"]
                                                           and [(one["name"], one["said"]) for one in whole["lists"]] == [("BIO 201", "4 assignments · 1 with no due date"), ("MATH 240", "3 assignments")]}

    # 9. Gradescope ends the sign-in: said on the card and on Home, with the list still there; signing in again asks nothing but the sign-in
    ended = site["sessions"][-1]
    site["sessions"].clear()
    keep_site()
    note("Check now", check_now(window))
    card_in_view(window)
    out = card(window)
    picture(window, "8_needs_your_sign_in")
    asked_before = len(by_noir())
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due p.part-quiet.bad') ? 'yes' : ''", 15)
    scroll_to(window, ".panel.due")
    trouble = text(window, ".panel.due p.part-quiet.bad")
    listed = len(rows(window))
    picture(window, "9_home_says_so_over_the_list")
    windows_before = len(by_the_window())
    note("Sign in again, on Home", press(window, "Sign in again", ".panel.due"))
    opened = until(lambda: len(sign_in_windows(window)) == 1 and len(by_the_window()) > windows_before, 25)
    time.sleep(1.5)
    fresh = by_the_window()[windows_before:]
    no_sheet = not js(window, "document.querySelector('#layer .dialog') ? 'open' : ''")
    (signin,) = sign_in_windows(window) if opened else (None,)
    note("the made-up password again", sign_in_there(signin, PASSWORD) if signin else "no window")
    back = until(lambda: ended not in keys.held.get("gradescope:session", ended) and len(sign_in_windows(window)) == 0, 30)
    go(window, "connections")
    wait_for(window, "(() => { const c = [...document.querySelectorAll('.conn')].find((c) => c.querySelector('h2').innerText.trim() === 'Gradescope'); return c && c.querySelector('.status').innerText.trim() === 'Checking for you' ? 'yes' : ''; })()", 20)
    again_card = card(window)
    check["9. signed out, and in again"] = {"card": out, "on Home": trouble, "rows still listed": listed, "the new window's first requests": fresh[:2], "no sheet again": no_sheet, "back": back, "card after": again_card["status"],
                                            "the old sign-in anywhere": anywhere(ended) + on_the_page(window, ended),
                                            "holds": out["status"] == "Needs your sign-in" and out["buttons"] == ["Sign in again", "Paste a list instead", "Sign out"]
                                            and any(one.startswith(gradescope.SIGN_IN_AGAIN) for one in out["quiet"]) and len(out["lists"]) == 2
                                            and len(trouble) == 1 and trouble[0].startswith(gradescope.SIGN_IN_AGAIN) and "Sign in again" in trouble[0] and listed >= 6
                                            and opened and fresh[0]["path"] == "/login" and fresh[0]["signed in"] is False and fresh[0]["cookies"] == []  # a window of its own: the last one's sign-in was not left in it
                                            and no_sheet and back and again_card["status"] == "Checking for you" and anywhere(ended) == [] and on_the_page(window, ended) == []
                                            and json.loads(keys.held["gradescope:session"]) == {"_gradescope_session": site["sessions"][-1]} and len(by_noir()) > asked_before}

    # 10. Gradescope turns the check away: Noir says it stopped, and tries again only when asked
    site["turn away"] = True
    note("Check now", check_now(window))
    card_in_view(window)
    stopped = card(window)
    wait_for(window, "(() => { const box = document.getElementById('toast'); return !box || box.hidden ? 'yes' : ''; })()", 8)  # the sign-in's own words, said a moment ago, are not this picture's
    picture(window, "10_stopped_and_not_worked_around")
    count = len(by_noir())
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due p.part-quiet.bad') ? 'yes' : ''", 15)
    home_says = text(window, ".panel.due p.part-quiet.bad")
    time.sleep(2.5)
    quiet = len(by_noir()) - count  # going to Home and back asks nothing more of a place that stopped
    site["turn away"] = False
    note("Check now, on Home", press(window, "Check now", ".panel.due"))
    until(lambda: len(by_noir()) > count, 15)
    time.sleep(1.5)
    go(window, "connections")
    wait_for(window, "document.querySelector('.conn') ? 'yes' : ''", 15)
    after = card(window)
    last = by_noir()[count - 1]
    check["10. turned away"] = {"card": stopped, "on Home": home_says, "asked while stopped": quiet, "the request that was turned away": last, "card after": after["status"],
                                "holds": stopped["status"] == "Stopped" and stopped["buttons"] == ["Check now", "Paste a list instead", "Sign out"] and any(one.startswith(gradescope.TURNED_AWAY) for one in stopped["quiet"])
                                and len(home_says) == 1 and home_says[0].startswith(gradescope.TURNED_AWAY) and "Check now" in home_says[0] and quiet == 0
                                and (last["method"], last["path"]) == ("GET", "/account") and after["status"] == "Checking for you"}

    # 11. Pasting instead says first that it would end the check; cancelled, nothing changes
    go(window, "connections")
    wait_for(window, "document.querySelector('.conn') ? 'yes' : ''", 15)
    note("Paste a list instead", press(window, "Paste a list instead"))
    wait_for(window, "document.querySelector('#layer .dialog textarea') ? 'yes' : ''", 10)
    day = TODAY + timedelta(days=2)
    pasted = f"Lab report 3\tNo Submission\tDec 1 at 9:00AM\t{day:%b} {day.day} at 11:59PM"
    note("paste a list", js(window, "(() => { const box = document.querySelector('#layer .dialog textarea'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); return 'pasted'; })()" % q(pasted)))
    wait_for(window, "document.querySelector('#layer .dialog .paste-found') && document.querySelector('#layer .dialog .paste-found').innerText.includes('ends') ? 'yes' : ''", 10)
    read = text(window, "#layer .dialog .paste-found > *")
    picture(window, "11_pasting_instead_says_what_it_ends", "dimmed")
    note("Cancel", press(window, "Cancel", "#layer .dialog"))
    check["11. pasting instead"] = {"read": read, "way": kept()["connections"]["gradescope"]["way"],
                                    "holds": any(one.startswith("Add them ends “Check it for me”: Noir forgets the sign-in it kept and stops checking.") for one in read)
                                    and kept()["connections"]["gradescope"]["way"] == "check" and "gradescope:session" in keys.held}

    # 12. Nothing went wrong on the page; Noir only ever asked Gradescope for the list of courses and each course's page
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    asked = by_noir()
    posted = [one for one in site["asked"] if one["method"] != "GET"]
    check["12. what else"] = {"errors": report["errors on the page"], "what Noir asked for": sorted({(one["method"], one["path"]) for one in asked}), "times": len(asked),
                              "what was posted, and by whom": [(one["by"], one["path"]) for one in posted], "any other cookie sent by Noir": sorted({name for one in asked for name in one["cookies"]} - {"_gradescope_session"}),
                              "secrets in a file": anywhere(PASSWORD, *site["sessions"], FEED),
                              "holds": report["errors on the page"] == [] and {(one["method"], one["path"]) for one in asked} == {("GET", "/account"), ("GET", "/courses/101"), ("GET", "/courses/102")}
                              and all(one["by"] == "the sign-in window" and one["path"] == "/login" for one in posted) and {name for one in asked for name in one["cookies"]} == {"_gradescope_session"}  # never a tracker's, nor the one that says a check was passed
                              and anywhere(PASSWORD, *site["sessions"], FEED) == [] and links_opened == [f"{BASE}/courses/101"]}
    (MADE / "keys.json").write_text(json.dumps(keys.held), encoding="utf-8")  # the play's own note of what its password store held: made-up values, outside Noir's folder


# ------------------------------------------------------------ the same folder, opened again


def again(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    go(window, "connections")
    wait_for(window, "document.querySelectorAll('.conn').length >= 3 ? 'yes' : ''", 20)
    until(lambda: len(by_noir()) >= 3, 20)  # as the window opens, the places are read again: nobody is asked anything
    time.sleep(1.5)
    card_in_view(window)
    opened = card(window)
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due .due-row') ? 'yes' : ''", 20)
    scroll_to(window, ".panel.due")
    drawn = rows(window)
    picture(window, "12_opened_again_still_checking")
    pre, eleven = titled(drawn, "Pre-lab questions 4"), titled(drawn, "Problem set 11")
    check["1. opened again"] = {"card": opened, "asked by Noir": by_noir(), "windows": len(webview.windows), "Pre-lab questions 4": pre, "Problem set 11": eleven,
                                "holds": opened["status"] == "Checking for you" and [(one["name"], one["value"]) for one in opened["lists"]] == [("BIO 201", "BIO 201"), ("MATH 240", "Math for engineers")]
                                and [(one["method"], one["path"], one["signed in"]) for one in by_noir()[:3]] == [("GET", "/account", True), ("GET", "/courses/101", True), ("GET", "/courses/102", True)]
                                and len(webview.windows) == 1 and pre and pre[0]["tick"] == "true" and len(eleven) == 1 and "New" in eleven[0]["tags"]}

    # 2. Signing out asks first, then forgets the sign-in and what was read; nothing at Gradescope is asked to change
    go(window, "connections")
    wait_for(window, "document.querySelector('.conn') ? 'yes' : ''", 15)
    note("Sign out", press(window, "Sign out"))
    wait_for(window, "document.querySelector('#layer .dialog') ? 'yes' : ''", 10)
    asked_first = text(window, "#layer .dialog .dialog-text")
    picture(window, "13_signing_out_asks_first", "dimmed")
    note("Sign out, in the question", press(window, "Sign out", "#layer .dialog"))
    wait_for(window, "(() => { const c = [...document.querySelectorAll('.conn')].find((c) => c.querySelector('h2').innerText.trim() === 'Gradescope'); return c && c.querySelector('.status').innerText.trim() === 'Not connected' ? 'yes' : ''; })()", 15)
    card_in_view(window)
    gone = card(window)
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due .due-row') ? 'yes' : ''", 20)
    left = rows(window)
    picture(window, "14_signed_out_only_the_calendar_is_listed")
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    posted = [one for one in site["asked"] if one["method"] != "GET"]
    check["2. signed out"] = {"asked first": asked_first, "card": gone, "kept": sorted(keys.held), "on disk": sorted(kept().get("connections", {})), "rows": [(one["title"], one["tags"]) for one in left],
                              "posted": posted, "errors": report["errors on the page"],
                              "holds": asked_first == ["Noir forgets the sign-in it kept and stops checking, and what it read is no longer listed. Nothing changes at Gradescope."]
                              and gone["status"] == "Not connected" and gone["ways"] == ["Check it for me", "Pasted list"] and sorted(keys.held) == ["canvas:link"]
                              and sorted(kept()["connections"]) == ["canvas"] and sorted(one["title"] for one in left) == ["Essay draft", "Lab report 3", "Problem set 9"]
                              and not any("Gradescope" in tag for one in left for tag in one["tags"]) and posted == [] and report["errors on the page"] == []
                              and anywhere(*site["sessions"]) == []}


# ------------------------------------------------------------ a school's own sign-in on the way, and Noir's window closed while the sign-in window is open

SCHOOL = "<html><head><title>Gradescope</title></head><body><h1>A made-up school's sign-in</h1><p>Its title says Gradescope. The window's own title says where it is.</p></body></html>"


class School(BaseHTTPRequestHandler):
    """Another site: a made-up school's own sign-in page, which a place's sign-in may pass through."""

    def log_message(self, *args):
        pass

    def do_GET(self):
        raw = SCHOOL.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def closing(window):
    check = report["checks"]
    school = ThreadingHTTPServer(("127.0.0.1", 0), School)
    threading.Thread(target=school.serve_forever, daemon=True).start()
    there = f"http://127.0.0.1:{school.server_address[1]}/sso/login"
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    go(window, "connections")
    wait_for(window, "document.querySelectorAll('.conn').length >= 3 ? 'yes' : ''", 20)
    card_in_view(window)
    note("Sign in to Gradescope", press(window, "Sign in to Gradescope"))
    wait_for(window, "document.querySelector('#layer .dialog .check-line') ? 'yes' : ''", 10)
    js(window, "(() => { const box = document.querySelector('#layer .dialog input:not([type=checkbox])'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); return box.value; })()" % q(BASE))
    js(window, "(() => { const box = document.querySelector('#layer .dialog input[type=checkbox]'); box.click(); return box.checked; })()")
    note("Open Gradescope's sign-in", press(window, "Open Gradescope's sign-in", "#layer .dialog"))
    opened = until(lambda: len(sign_in_windows(window)) == 1 and any(one["path"] == "/login" for one in by_the_window()), 25)
    time.sleep(1.5)
    (signin,) = sign_in_windows(window) if opened else (None,)
    own = title_of(signin) if signin else ""

    # 1. On another site's page (a school's own sign-in) the window's title says so, whatever that page calls itself; Noir asks nothing
    if signin:
        signin.load_url(there)
    moved = until(lambda: signin is not None and "now on" in title_of(signin), 20)
    time.sleep(1.0)
    title = title_of(signin) if signin else ""
    if signin:
        picture(signin, "15_on_a_schools_own_page_the_title_says_where", "theirs")
    check["1. another site's page"] = {"at Gradescope's own": own, "at the school's": title, "asked by Noir": by_noir(), "kept": sorted(keys.held),
                                       "holds": opened and moved and own == f"Gradescope's own page · {BASE}/login" and title == f"Signing in to Gradescope · now on {there}"
                                       and by_noir() == [] and sorted(keys.held) == ["canvas:link"]}

    # 2. Noir's own window closed with the sign-in window still open: that window goes with it, and the program ends
    card_in_view(window)
    waiting = card(window)
    window.destroy()  # as the X does
    gone = until(lambda: len(webview.windows) == 0, 20)
    check["2. Noir's window closed"] = {"card before": waiting["status"], "windows left": len(webview.windows), "kept": sorted(keys.held), "asked by Noir": by_noir(),
                                        "holds": waiting["status"] == "Waiting for your sign-in" and gone and sorted(keys.held) == ["canvas:link"] and by_noir() == []
                                        and "gradescope" not in kept().get("connections", {})}
    school.shutdown()


# ------------------------------------------------------------ the window

links_opened = []
keys = MemoryKeys()
if PART == "again":
    keys.held.update(json.loads((MADE / "keys.json").read_text(encoding="utf-8")))
if PART == "closing":
    keys.held["canvas:link"] = json.loads((MADE / "keys.json").read_text(encoding="utf-8"))["canvas:link"]  # signed out of Gradescope by the window before


class Played(workspace.Bridge):
    def open_link(self, link):  # written down, not opened: the play opens nothing in the browser
        links_opened.append(link)
        return True


places = Connections(keys=keys, opener=workspace.sign_in_window)  # the real sign-in window, as the app's own main() gives it
if PART == "first":
    connected = places.connect("canvas", "feed", {"link": f"{BASE}{FEED}"})  # as step 1's form does
    report["connected before the window opened"] = {"ok": connected["ok"], "found": connected.get("found")}
bridge = Played(SavedWorkspace(saved_path()), connections=places)
places.watch(bridge._told_places)


def play(window):
    try:
        {"first": first, "again": again, "closing": closing}[PART](window)
        report["ran to its end"] = True
        report["every check holds"] = all(one.get("holds") for one in report["checks"].values())
        report["links opened"] = links_opened
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        report["asked of the stand-in"] = site["asked"]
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
window.events.closed += places.stop  # as the app's own main() does: a place's sign-in window goes with Noir's own
webview.start(play, window)
server.shutdown()
if not report.get("every check holds") and not report.get("error"):
    report["error"] = "not every check held" if report.get("ran to its end") else "the window was closed before the play ended"
(MADE / f"real_window_{PART}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
