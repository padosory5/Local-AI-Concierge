"""The school pilot, step 5, in the real window (20 December 2026): the week's summary, a class that
repeats hidden from Home, a Gradescope list pasted for a course, a thing both list shown once, a thing
they list on different days shown twice, a Done ticked in Noir, and Start on it on a pasted thing.

The real window, the real bridge and Noir's real Connections, on a temporary data folder. Canvas's
calendar link is played by a stand-in on this computer only (127.0.0.1): a made-up calendar, its dates
set around the moment of the play, with a lecture that meets three times a week and made-up things to
hand in; it is connected before the window opens (step 1's play pressed that form). What is pasted is
a made-up course list, written the way a browser copies a table. Nothing reaches the internet or
Gradescope, and the computer's real password store is never touched: the play's password store is
memory (MemoryKeys), and the second window is given what the first one held. No model is asked
anything. The second window's calendar has one thing a day later, as a moved date.

    python real_window.py            # plays both windows, one after the other, and writes real_window.json

The page's own buttons are pressed and its own boxes filled by script; no real mouse or keys. The
pictures and the record are put here only when both windows played to the end with every check holding.
"""
import ctypes
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FEED = "/feeds/calendars/user_madeUpForThePlay5521.ics"  # the link is a secret: whoever holds it reads the calendar

if len(sys.argv) < 4:
    # The parent: a data folder and a port of its own, then the two windows, each in a program of its own.
    import shutil
    import socket

    home = tempfile.mkdtemp(prefix="noir-school-step-5-")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    made = Path(tempfile.mkdtemp(prefix="noir-school-step-5-made-"))
    report = {"home": home, "the stand-in calendar": f"http://127.0.0.1:{port}"}
    for part in ("first", "again"):
        done = subprocess.run([sys.executable, __file__, part, home, str(port), str(made)], capture_output=True, text=True, encoding="utf-8", timeout=900)
        found = made / f"real_window_{part}.json"
        report[part] = json.loads(found.read_text(encoding="utf-8")) if found.exists() else {"error": done.stderr[-3000:]}
        if found.exists():
            found.unlink()
        if done.returncode or report[part].get("error") or not report[part].get("every check holds"):
            report[part]["stderr"] = done.stderr[-3000:]
            break
    # Whole only with every picture kept too: one left out would leave an earlier play's in its place.
    whole = all(report.get(part, {}).get("every check holds") and all(one.get("kept") for one in report[part].get("pictures", {}).values()) for part in ("first", "again"))
    if whole:  # only a play that went to its end takes the place of what is here
        for file in sorted(made.glob("*.png")):
            shutil.copyfile(file, HERE / file.name)
        (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    brief = {part: {key: value for key, value in report.get(part, {}).items() if key not in ("steps", "trace")} for part in ("first", "again")}
    print(json.dumps(brief, indent=1, ensure_ascii=False)[:20000])
    print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {made}")
    sys.exit(0 if whole else 1)

PART, HOME, PORT, MADE = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.connections import Connections, MemoryKeys, connections_path  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

BASE = f"http://127.0.0.1:{PORT}"
OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)
report = {"part": PART, "steps": [], "pictures": {}, "checks": {}}
q = json.dumps

# ------------------------------------------------------------ the stand-in calendar

calendar = {"asked": []}
NOW = datetime.now().astimezone()
TODAY = NOW.date()


def on(days, hour=None, minute=0):
    """A day from today, with a time on this computer's clock, or none (a thing due by the day's end, as Canvas writes 23:59)."""
    day = TODAY + timedelta(days=days)
    if hour is None:
        return f"DTSTART;VALUE=DATE:{day:%Y%m%d}"
    return f"DTSTART:{datetime(day.year, day.month, day.day, hour, minute).astimezone().astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"


def event(uid, title, course, when):
    return f"BEGIN:VEVENT\r\nUID:{uid}\r\n{when}\r\nSUMMARY:{title} [{course}]\r\nEND:VEVENT\r\n"


MOVED = 1 if PART == "again" else 0  # the second window's calendar has the essay a day later
LECTURES = [days for days in range(-12, 26) if (TODAY + timedelta(days=days)).weekday() in (0, 2, 4)]  # Mondays, Wednesdays and Fridays
THINGS = [  # (Canvas's id, title, course, when)
    ("event-assignment-1", "Lab report 3", "BIO 201", on(2)),
    ("event-assignment-2", "Problem set 9", "MATH 240", on(0)),
    ("event-assignment-3", "Quiz 6", "BIO 201", on(4, 14)),
    ("event-assignment-4", "Reading response 4", "ENGL 110", on(1, 9)),
    ("event-assignment-5", "Essay draft", "ENGL 110", on(5 + MOVED)),
    ("event-assignment-6", "Problem set 8", "MATH 240", on(-2)),
]
BODY = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//made up for the play//EN\r\n"
        + "".join(event(f"event-calendar-event-{100 + at}", "Lecture", "BIO 201", on(days, 10)) for at, days in enumerate(LECTURES))
        + "".join(event(f"event-calendar-event-{200 + at}", "Office hours", "ENGL 110", on(days, 15)) for at, days in enumerate((3, 10)))
        + "".join(event(*one) for one in THINGS) + "END:VCALENDAR\r\n")
LECTURES_AHEAD = sum(1 for days in LECTURES if 0 <= days <= 7)


def written(days, hour, minute=0):
    """A date as a browser copies it from a Gradescope table: "Dec 22 at 5:00PM"."""
    day = TODAY + timedelta(days=days)
    return f"{day:%b} {day.day} at {(hour % 12) or 12}:{minute:02d}{'AM' if hour < 12 else 'PM'}"


PASTE = ("Name\tStatus\tReleased\tDue (PST)\n"
         f"Lab report 3\tSubmitted\t{written(-5, 0)}\t{written(2, 23, 59)}\n"  # the calendar's day: one row, handed in as the paste says
         f"Quiz 6\tNo Submission\t{written(-1, 9)}\t{written(5, 17)}\n"  # the calendar has it the day before: two rows, each saying so
         f"Homework 7\tNo Submission\t{written(-1, 9)}\t{written(3, 17)}\n"  # only here
         "Lab report 4\tNo Submission\n")  # no due date yet: left out, and said


class Calendar(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        calendar["asked"].append({"path": "the calendar link" if path == FEED else path, "method": "GET"})  # the link itself is never written down
        raw = BODY.encode("utf-8") if path == FEED else b""
        self.send_response(200 if path == FEED else 404)
        self.send_header("Content-Type", "text/calendar; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):  # nothing at the place is ever changed: a request that would is written down, and refused
        calendar["asked"].append({"path": urlsplit(self.path).path, "method": "POST"})
        self.send_response(405)
        self.end_headers()


server = ThreadingHTTPServer(("127.0.0.1", PORT), Calendar)
threading.Thread(target=server.serve_forever, daemon=True).start()

# ------------------------------------------------------------ reading and pressing the page

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason)));"
PRESS = """(() => { const box = %s ? document.querySelector(%s) : document; if (!box) return 'no such place'; const one = [...box.querySelectorAll('button')].find((x) => x.innerText.trim() === %s && !x.disabled); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""
TEXT = "(() => { const t = %s; return JSON.stringify([...document.querySelectorAll(%s)].map((n) => t(n))); })()" % (T, "%s")
TOAST = "(() => { const box = document.getElementById('toast'); return box && !box.hidden ? box.innerText.trim() : ''; })()"
STORE = "JSON.stringify((() => { const s = window.noir.store; return %s; })())"
ROW_PRESS = """(() => { const row = [...document.querySelectorAll(%s)].find((r) => r.querySelector('.due-title') && r.querySelector('.due-title').innerText.startsWith(%s)); if (!row) return 'no such row';
  const one = %s === 'tick' ? row.querySelector('.due-tick') : [...row.querySelectorAll('button')].find((b) => b.innerText.trim() === %s && !b.disabled); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""
ROWS = """JSON.stringify([...document.querySelectorAll(%s)].map((r) => ({ title: (r.querySelector('.due-title') || {}).firstChild ? r.querySelector('.due-title').firstChild.textContent.trim() : '',
  tags: [...r.querySelectorAll('.due-tag')].map((t) => t.innerText.trim()), sub: r.querySelector('.due-sub') ? r.querySelector('.due-sub').innerText.trim() : '',
  tick: r.querySelector('.due-tick') ? r.querySelector('.due-tick').getAttribute('aria-pressed') : null })))"""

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


def store(window, expression):
    return got(window, STORE % expression)


def text(window, selector):
    return got(window, TEXT % q(selector))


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
    # Taken the moment the window opened, one picture was its title bar's three buttons, 199 by 34 (21 Dec): it waits for the window's size.
    for _ in range(50):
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
    keep = bool(drawn) and width >= 800 and height >= 500 and (own > 0.5 or (dimmed and dark > 0.85))
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "share in the page's own colours": round(own, 2), "share that is dark": round(dark, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")


def scroll_to(window, selector):
    js(window, f"(() => {{ const one = document.querySelector({q(selector)}); if (one) one.scrollIntoView({{ block: 'start' }}); }})()")
    time.sleep(0.4)


def kept_marks():
    path = connections_path()
    return json.loads(path.read_text(encoding="utf-8")).get("marks", {}) if path.exists() else {}


def link_anywhere():
    """Whether the calendar link is in any file of Noir's folder: it is kept in the password store and nowhere else."""
    return [str(path.relative_to(HOME)) for path in sorted(HOME.rglob("*")) if path.is_file() and FEED.encode("utf-8") in path.read_bytes()]


def titled(drawn, title):
    return [one for one in drawn if one["title"] == title]


# ------------------------------------------------------------ the first window


def first(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.5)

    # 1. Home: the week's summary, lectures folded and offered for hiding, and nothing called overdue
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due .due-summary') ? 'yes' : ''", 20)
    scroll_to(window, ".panel.due")
    summary = text(window, ".panel.due .due-summary > div")
    folds = text(window, ".panel.due .due-events")
    offer = text(window, ".panel.due .due-offer")
    badge = text(window, ".panel.due .badge")
    drawn = rows(window)
    picture(window, "1_home_the_week_and_a_class_that_repeats")
    check["1. the week's summary"] = {"summary": summary, "folds": folds, "offer": offer, "badge": badge, "rows": [one["title"] for one in drawn],
                                      "holds": len(summary) == 3 and summary[0].startswith("This week: ") and "Nothing is shown as overdue from Canvas's calendar link" in summary[1]
                                      and "Problem set 9 is due today" in summary[1] and not any(one["title"] == "Lecture" for one in drawn)
                                      and any("calendar event" in one for one in folds) and len(offer) == 1 and "“Lecture” in BIO 201" in offer[0]
                                      and not any("Office hours" in one for one in offer) and not any("Overdue" in one for one in text(window, ".panel.due .due-group"))}

    # 2. A section's calendar events unfold under it, and fold again
    note("open the fold", js(window, "(() => { const one = document.querySelector('.panel.due .due-events'); if (!one) return 'none'; one.click(); return 'pressed'; })()"))
    time.sleep(0.6)
    unfolded = rows(window)
    note("fold it again", js(window, "(() => { const one = document.querySelector('.panel.due .due-events'); if (!one) return 'none'; one.click(); return 'pressed'; })()"))
    time.sleep(0.6)
    check["2. folded and unfolded"] = {"unfolded": [one["title"] for one in unfolded], "folded again": [one["title"] for one in rows(window)],
                                       "holds": any(one["title"] == "Lecture" for one in unfolded) and not any(one["title"] == "Lecture" for one in rows(window))
                                       and all(one["tick"] is None for one in unfolded if one["title"] in ("Lecture", "Office hours"))}

    # 3. Hide the lecture from Home: kept beside the connections, said with Show again
    note("Hide it from Home", press(window, "Hide it from Home", ".panel.due"))
    wait_for(window, "document.querySelector('.panel.due .due-hidden') ? 'yes' : ''", 10)
    hidden = text(window, ".panel.due .due-hidden")
    picture(window, "2_the_lecture_hidden_from_home")
    check["3. hidden from Home"] = {"line": hidden, "offers": text(window, ".panel.due .due-offer"), "kept": kept_marks().get("hidden"), "folds": text(window, ".panel.due .due-events"),
                                    "holds": hidden == [f"Hidden from Home: Lecture, BIO 201 ({len([d for d in LECTURES if -14 <= d <= 28])}) | Show again"]
                                    and text(window, ".panel.due .due-offer") == [] and kept_marks().get("hidden") == [["canvas", "BIO 201", "Lecture"]]}

    # 4. A Gradescope list pasted for BIO 201: read before anything is kept, then added
    go(window, "connections")
    wait_for(window, "[...document.querySelectorAll('button')].some((b) => b.innerText.trim() === \"Paste a course's list\") ? 'yes' : ''", 10)
    card = [one for one in text(window, ".conn-card, .card, .place") if "Gradescope" in one]
    note("Paste a course's list", press(window, "Paste a course's list"))
    wait_for(window, "document.querySelector('#layer .dialog textarea') ? 'yes' : ''", 10)
    options = got(window, "JSON.stringify([...document.querySelectorAll('#layer .dialog select option')].map((o) => o.textContent))")
    note("choose BIO 201", js(window, "(() => { const s = document.querySelector('#layer .dialog select'); s.value = 'BIO 201'; s.dispatchEvent(new Event('change', { bubbles: true })); return s.value; })()"))
    note("paste the list", js(window, "(() => { const box = document.querySelector('#layer .dialog textarea'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); return 'pasted'; })()" % q(PASTE)))
    wait_for(window, "document.querySelector('#layer .dialog .paste-found') && document.querySelector('#layer .dialog .paste-found').innerText.trim() ? 'yes' : ''", 10)
    read = text(window, "#layer .dialog .paste-found > *")
    before = kept_marks(), connections_path().read_text(encoding="utf-8")
    picture(window, "3_a_gradescope_list_read_before_it_is_kept", dimmed=True)
    note("Add them", press(window, "Add them", "#layer .dialog"))
    time.sleep(0.8)
    toast = js(window, TOAST)
    saved = json.loads(connections_path().read_text(encoding="utf-8"))
    check["4. a pasted list"] = {"card before": card, "courses offered": options, "read": read, "toast": toast, "kept": saved["connections"].get("gradescope", {}).get("lists"),
                                 "holds": options[:3] == ["BIO 201", "ENGL 110", "MATH 240"] and options[-1] == "Another course" and read and read[0] == "Found 3 assignments with a due date."
                                 and any("already on Canvas (Lab report 3)" in one for one in read) and any(one.startswith("Quiz 6 is also on Canvas, due ") for one in read)
                                 and any("Lab report 4" in one for one in read) and '"gradescope"' not in before[1] and toast == "Added 3 assignments for BIO 201."
                                 and list(saved["connections"]["gradescope"]["lists"]) == ["BIO 201"] and PASTE not in json.dumps(saved)}

    # 4b. Paste again (the second review, 21 December): it opens on that list's own course, says whose list Add them would take the
    # place of before anything is kept, and Cancel keeps nothing
    wait_for(window, "[...document.querySelectorAll('.conn-list button')].some((b) => b.innerText.trim() === 'Paste again') ? 'yes' : ''", 10)
    note("Paste again", press(window, "Paste again", ".conn-list"))
    wait_for(window, "document.querySelector('#layer .dialog textarea') ? 'yes' : ''", 10)
    course = got(window, "JSON.stringify(document.querySelector('#layer .dialog select').value)")
    note("paste the list again", js(window, "(() => { const box = document.querySelector('#layer .dialog textarea'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); return 'pasted'; })()" % q(PASTE)))
    wait_for(window, "document.querySelector('#layer .dialog .paste-found') && document.querySelector('#layer .dialog .paste-found').innerText.includes('takes the place') ? 'yes' : ''", 10)
    again_read = text(window, "#layer .dialog .paste-found > *")
    kept_before = connections_path().read_text(encoding="utf-8")
    note("Cancel", press(window, "Cancel", "#layer .dialog"))
    check["4b. paste again"] = {"course": course, "read": again_read,
                                "holds": course == "BIO 201" and any(one.startswith("Add them takes the place of BIO 201's list, pasted ") and one.endswith(", with 3 assignments.") for one in again_read)
                                and connections_path().read_text(encoding="utf-8") == kept_before and not js(window, "document.querySelector('#layer .dialog') ? 'open' : ''")}

    # 5. Home with both: one row for a thing both list that day, two for one they list on different days
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due .due-tag.from') ? 'yes' : ''", 10)
    scroll_to(window, ".panel.due")
    drawn = rows(window)
    lab, quiz, homework = titled(drawn, "Lab report 3"), titled(drawn, "Quiz 6"), titled(drawn, "Homework 7")
    picture(window, "4_home_with_canvas_and_gradescope")
    check["5. shown once, or twice"] = {"Lab report 3": lab, "Quiz 6": quiz, "Homework 7": homework, "source": text(window, ".panel.due .due-source"),
                                        "holds": len(lab) == 1 and lab[0]["tags"] == ["Handed in", "Canvas · Gradescope"] and lab[0]["tick"] is None
                                        and len(quiz) == 2 and all("also on " in one["sub"] for one in quiz) and sorted(one["tags"][-1] for one in quiz) == ["Canvas", "Gradescope"]
                                        and len(homework) == 1 and homework[0]["tags"] == ["Not handed in", "Gradescope"] and "as pasted" in homework[0]["sub"]}

    # 6. Done, ticked in Noir: kept by Canvas's own id for the essay
    summary_before = text(window, ".panel.due .due-summary > div")
    note("tick the essay", on_row(window, "Essay draft", "tick"))
    wait_for(window, "[...document.querySelectorAll('.panel.due .due-row')].some((r) => r.innerText.includes('Essay draft') && r.querySelector('.due-tick.on')) ? 'yes' : ''", 10)
    essay = titled(rows(window), "Essay draft")
    summary_after = text(window, ".panel.due .due-summary > div")
    picture(window, "5_the_essay_ticked_done")
    check["6. done, in Noir"] = {"essay": essay, "summary before": summary_before, "summary after": summary_after, "kept": sorted(kept_marks().get("done", {})),
                                 "holds": essay and essay[0]["tick"] == "true" and "Done" in essay[0]["tags"] and sorted(kept_marks().get("done", {})) == ["canvas:feed:event-assignment-5"]
                                 and "Essay draft" not in summary_after[1] and summary_before[2] != summary_after[2]}

    # 7. A Space for each course: BIO 201's lists the pasted list's things, and its lectures, though Home doesn't
    note("Make a Space for each course", press(window, "Make a Space for each course", ".panel.due"))
    wait_for(window, "document.querySelector('#layer .dialog .course-row') ? 'yes' : ''", 10)
    sheet = text(window, "#layer .dialog .course-row")
    note("Make the Spaces", press(window, "Make the Spaces", "#layer .dialog"))
    time.sleep(0.8)
    bio = store(window, "(s.all('spaces').find((one) => one.name === 'BIO 201') || {}).id || ''")
    go(window, f"space/{bio}")
    wait_for(window, "document.querySelector('.panel.due') ? 'yes' : ''", 10)
    head = text(window, ".panel.due h2")
    course_rows = [one["title"] for one in rows(window)]
    course_folds = text(window, ".panel.due .due-events")
    picture(window, "6_bio_201_space_with_both_lists")
    check["7. the course's Space"] = {"sheet": sheet, "head": head, "rows": course_rows, "folds": course_folds,
                                      "holds": len(sheet) == 3 and head == ["Due in BIO 201"] and sorted(course_rows) == ["Homework 7", "Lab report 3", "Quiz 6", "Quiz 6"]
                                      # Under Today and the next seven days, together: one fold held them all only on a day with no lecture (21 Dec, a Monday, had one).
                                      and sum(int(one.split()[0]) for one in course_folds) == LECTURES_AHEAD}

    # 8. Start on it on a pasted thing: where its instructions are, and nothing asked of anyone
    asked = len(calendar["asked"])
    note("Start on it, Homework 7", on_row(window, "Homework 7", "Start on it"))
    wait_for(window, "[...document.querySelectorAll('#layer p')].some((p) => p.innerText.includes('are in Gradescope')) ? 'yes' : ''", 10)
    said = [one for one in text(window, "#layer p") if "Gradescope" in one]
    written_in = got(window, "JSON.stringify((document.querySelector('#layer textarea.brief-box') || {}).value || '')")
    where = got(window, "JSON.stringify((document.querySelector('#layer select') || {}).value || '')")
    picture(window, "7_start_on_it_from_a_pasted_list", dimmed=True)
    note("Cancel", press(window, "Cancel", "#layer"))
    time.sleep(0.6)
    check["8. start on it"] = {"said": said, "written in": written_in, "space": where == bio, "asked of the calendar": len(calendar["asked"]) - asked,
                               "holds": said == ["Its instructions are in Gradescope: Noir has only its title and when it is due, from the list you pasted. Paste them here, or add them as a file."]
                               and "Homework 7, for BIO 201." in written_in and where == bio and len(calendar["asked"]) == asked}

    # 9. Nothing went wrong on the page, the link is in no file of Noir's, and nothing at the place was asked to change
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["9. what else"] = {"errors": report["errors on the page"], "link in a file": link_anywhere(), "asked": calendar["asked"],
                             "holds": report["errors on the page"] == [] and link_anywhere() == [] and all(one["method"] == "GET" and one["path"] == "the calendar link" for one in calendar["asked"])}
    (MADE / "keys.json").write_text(json.dumps(keys.held), encoding="utf-8")  # the play's own note of what its password store held: made-up values, outside Noir's folder


# ------------------------------------------------------------ the same folder, opened again, the essay a day later


def again(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.5)
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due .due-tag.from') ? 'yes' : ''", 20)
    scroll_to(window, ".panel.due")
    drawn = rows(window)
    essay = titled(drawn, "Essay draft")
    hidden = text(window, ".panel.due .due-hidden")
    picture(window, "8_opened_again_the_essay_moved_and_still_done")
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["1. opened again"] = {"essay": essay, "hidden": hidden, "Lab report 3": titled(drawn, "Lab report 3"), "Quiz 6": titled(drawn, "Quiz 6"), "errors": report["errors on the page"],
                                "read again": len(calendar["asked"]), "link in a file": link_anywhere(),
                                "holds": essay and essay[0]["tick"] == "true" and "Done" in essay[0]["tags"] and hidden and hidden[0].startswith("Hidden from Home: Lecture, BIO 201")
                                and len(titled(drawn, "Lab report 3")) == 1 and len(titled(drawn, "Quiz 6")) == 2 and not any(one["title"] == "Lecture" for one in drawn)
                                and report["errors on the page"] == [] and len(calendar["asked"]) >= 1 and link_anywhere() == []}


# ------------------------------------------------------------ the window

links_opened = []
keys = MemoryKeys()
if PART == "again":
    keys.held.update(json.loads((MADE / "keys.json").read_text(encoding="utf-8")))


class Played(workspace.Bridge):
    def open_link(self, link):  # written down, not opened: the play opens nothing in the browser
        links_opened.append(link)
        return True


places = Connections(keys=keys)
if PART == "first":
    connected = places.connect("canvas", "feed", {"link": f"{BASE}{FEED}"})  # as step 1's form does
    report["connected before the window opened"] = {"ok": connected["ok"], "found": connected.get("found")}
bridge = Played(SavedWorkspace(saved_path()), connections=places)
places.watch(bridge._told_places)


def play(window):
    try:
        (first if PART == "first" else again)(window)
        report["ran to its end"] = True
        report["every check holds"] = all(one.get("holds") for one in report["checks"].values())
        report["asked of the stand-in"] = calendar["asked"]
        report["links opened"] = links_opened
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
    report["error"] = "not every check held" if report.get("ran to its end") else "the window was closed before the play ended"
(MADE / f"real_window_{PART}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
