"""The school pilot, step 4, in the real window (20 December 2026): a Space for each course, Start on it,
asking a course's notes, and skills made in the app.

The real window, the real bridge, Noir's real Connections, the real engine and the built-in model, on
a temporary data folder. Canvas is played by a stand-in on this computer only (127.0.0.1): made-up
courses, made-up things with dates set around the moment of the play, each assignment's made-up
instructions, and a made-up token, connected before the window opens (step 1's play pressed that
form). The course's folder holds made-up notes of a made-up lecture (step 3's). Nothing here reaches
the internet, and the computer's real password store is never touched: the play's password store is
memory (MemoryKeys), and the second window is given what the first one held. Windows' own file and
folder dialogs are answered by the play, and Open is written down, not opened.

    python real_window.py            # plays both windows, one after the other, and writes real_window.json

The page's own buttons are pressed and its own boxes filled by script; no real mouse or keys. The
pictures and the record are put here only when both windows played to the end with every check holding.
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
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MADE_UP = "made-up-token-for-the-play-5521"
QUESTION = "When is the midterm, and what does it cover?"

if len(sys.argv) < 4:
    # The parent: a data folder, a course folder and a port of its own, then the two windows, each in a program of its own.
    import socket

    home = tempfile.mkdtemp(prefix="noir-school-step-4-")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    made = Path(tempfile.mkdtemp(prefix="noir-school-step-4-made-"))
    course = made / "BIO 201 notes"
    course.mkdir()
    shutil.copyfile(REPO / "evals/school/step-3/built-notes-text-1.md", course / "Lecture 9 notes.md")  # made-up notes of a made-up lecture
    other = made / "A skill from another app" / "flash-cards"
    other.mkdir(parents=True)
    (other / "SKILL.md").write_text("---\nname: flash-cards\ndescription: Turns notes into question and answer cards.\n---\n\nMake question and answer cards from these notes, one fact a card.\n", encoding="utf-8")
    (other / "make_cards.py").write_text("raise SystemExit('this is never run')\n", encoding="utf-8")
    report = {"home": home, "the stand-in Canvas": f"http://127.0.0.1:{port}", "course folder": str(course)}
    for part in ("first", "again"):
        done = subprocess.run([sys.executable, __file__, part, home, str(port), str(made)], capture_output=True, text=True, encoding="utf-8", timeout=900)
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
        for file in sorted(made.glob("*.md")):
            shutil.copyfile(file, HERE / file.name)
        (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    brief = {part: {key: value for key, value in report.get(part, {}).items() if key not in ("steps", "trace")} for part in ("first", "again")}
    print(json.dumps(brief, indent=1, ensure_ascii=False)[:20000])
    print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {made}")
    sys.exit(0 if whole else 1)

PART, HOME, PORT, MADE = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
COURSE = MADE / "BIO 201 notes"
OTHER = MADE / "A skill from another app" / "flash-cards"
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge import skills  # noqa: E402
from concierge.connections import canvas  # noqa: E402
from concierge.connections import Connections, MemoryKeys  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

BASE = f"http://127.0.0.1:{PORT}"
ASKS = next(one for one in skills.load(shipped_only=True) if one.starts)
OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)
report = {"part": PART, "steps": [], "pictures": {}, "checks": {}}
q = json.dumps

# ------------------------------------------------------------ the stand-in Canvas

school = {"asked": []}
NOW = datetime.now().astimezone()


def local(days, hour, minute=0):
    return (NOW + timedelta(days=days)).replace(hour=hour, minute=minute, second=0, microsecond=0).astimezone(timezone.utc)


def stamp(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


COURSES = [{"id": 1, "course_code": "BIO 201"}, {"id": 2, "course_code": "MATH 240"}, {"id": 3, "course_code": "ENGL 110"}]
THINGS = [  # (id, course, title, when, kind, handed in?, missing?)
    (1, 1, "Lab report 3", local(2, 23, 59), "assignment", False, False),
    (2, 2, "Problem set 9", local(0, 23, 59), "assignment", False, False),
    (3, 3, "Reading response", local(3, 17), "assignment", True, False),
    (4, 1, "Quiz 6", local(4, 14), "quiz", False, False),
    (5, 3, "Essay draft", local(5, 23, 59), "assignment", False, False),
]
INSTRUCTIONS = {  # each thing's own record, as Canvas keeps it: made up
    "/api/v1/courses/1/assignments/1": {"name": "Lab report 3", "due_at": stamp(local(2, 23, 59)), "points_possible": 20,
                                        "description": "<h3>Lab report 3: titration</h3><p>Write up last week's titration lab as a short report.</p><ul><li>At most three pages, as a PDF.</li>"
                                                       "<li>Sections: aim, method, results (with the table of volumes), discussion.</li><li>Cite the lab manual and one other source.</li></ul>"
                                                       "<p>Marked out of 20: results 8, discussion 8, presentation 4.</p>"},
    "/api/v1/courses/1/quizzes/4": {"title": "Quiz 6", "due_at": stamp(local(4, 14)), "description": "<p>Ten questions on chapters 4 and 5. One attempt, 30 minutes.</p>"},
}


def row(ident, course, title, when, kind, handed, missing):
    return {"context_type": "Course", "course_id": course, "plannable_id": str(ident), "plannable_type": kind, "plannable_date": stamp(when), "plannable": {"title": title},
            "submissions": {"submitted": bool(handed), "missing": bool(missing), "excused": False, "graded": False}, "planner_override": None,
            "html_url": f"/courses/{course}/{'quizzes' if kind == 'quiz' else 'assignments'}/{ident}"}


class Canvas(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, code, body):
        raw = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        path, given = urlsplit(self.path).path, self.headers.get("Authorization", "")
        # What is written down of a request never holds the token: only whether one came, and whether it was the right one.
        school["asked"].append({"path": path, "token": "right" if given == f"Bearer {MADE_UP}" else "wrong" if given else "none", "method": "GET"})
        if given != f"Bearer {MADE_UP}":
            return self.answer(401, {"errors": [{"message": "Invalid access token."}]})
        if path == "/api/v1/courses":
            return self.answer(200, COURSES)
        if path == "/api/v1/planner/items":
            return self.answer(200, [row(*one) for one in THINGS])
        if path in INSTRUCTIONS:
            return self.answer(200, INSTRUCTIONS[path])
        return self.answer(404, {"errors": [{"message": "The specified resource does not exist."}]})

    def do_POST(self):  # nothing at the place is ever changed: a request that would is written down, and refused
        school["asked"].append({"path": urlsplit(self.path).path, "method": "POST"})
        self.answer(405, {})


server = ThreadingHTTPServer(("127.0.0.1", PORT), Canvas)
threading.Thread(target=server.serve_forever, daemon=True).start()

# ------------------------------------------------------------ reading and pressing the page

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason)));"
SIDE = """(() => { const one = [...document.querySelectorAll('#sidebar .nav-item')].find((x) => x.innerText.trim() === %s); if (!one) return 'no such line'; one.click(); return 'pressed'; })()"""
PRESS = """(() => { const box = %s ? document.querySelector(%s) : document; if (!box) return 'no such place'; const one = [...box.querySelectorAll('button')].find((x) => x.innerText.trim() === %s && !x.disabled); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""
TEXT = "(() => { const t = %s; return JSON.stringify([...document.querySelectorAll(%s)].map((n) => t(n))); })()" % (T, "%s")
TOAST = "(() => { const box = document.getElementById('toast'); return box && !box.hidden ? box.innerText.trim() : ''; })()"
STORE = "JSON.stringify((() => { const s = window.noir.store; return %s; })())"
FILL = """(() => { const node = document.querySelectorAll(%s)[%d]; if (!node) return 'no such box'; node.value = %s; node.dispatchEvent(new Event('input', { bubbles: true })); return 'filled'; })()"""
TICK = """(() => { const node = document.querySelectorAll(%s)[%d]; if (!node) return 'no such box'; node.click(); return 'ticked'; })()"""
ROW_PRESS = """(() => { const row = [...document.querySelectorAll(%s)].find((r) => r.innerText.includes(%s)); if (!row) return 'no such row'; const one = [...row.querySelectorAll('button')].find((b) => b.innerText.trim() === %s && !b.disabled); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""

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


def press(window, label, where=""):
    out = js(window, PRESS % (q(where), q(where), q(label)))
    time.sleep(0.5)
    return out


def note(what, seen):
    report["steps"].append({"what": what, "seen": seen})
    return seen


def go(window, where):
    js(window, f"window.noir.app.go({q(where)})")
    time.sleep(0.7)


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


def scroll_to(window, selector):
    js(window, f"(() => {{ const one = document.querySelector({q(selector)}); if (one) one.scrollIntoView({{ block: 'start' }}); }})()")
    time.sleep(0.4)


def mine_on_disk():
    """The user's own skills folder, as the app's side wrote it."""
    folder = skills.skills_dir()
    return {str(path.relative_to(folder)).replace("\\", "/"): path.read_text(encoding="utf-8") for path in sorted(folder.rglob("*")) if path.is_file()} if folder.exists() else {}


def token_anywhere():
    found = []
    for path in sorted(HOME.rglob("*")):
        if path.is_file() and MADE_UP in path.read_bytes().decode("utf-8", "replace"):
            found.append(str(path.relative_to(HOME)))
    return found


# ------------------------------------------------------------ the first window


def first(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.5)

    # 1. Home: what is due, each thing with Start on it, and the courses with no Space yet
    go(window, "home")
    wait_for(window, "document.querySelector('.panel.due .due-row') ? 'yes' : ''", 20)
    scroll_to(window, ".panel.due")
    rows = text(window, ".panel.due .due-row")
    line = text(window, ".panel.due .due-courses")
    picture(window, "1_home_due_with_start_on_it")
    spaces_before = store(window, "s.all('spaces').map((one) => one.name)")
    check["1. Home"] = {"rows": rows, "line": line, "spaces": spaces_before, "asked": [one["path"] for one in school["asked"]],
                        "holds": len(rows) == 5 and all("Start on it" in one for one in rows if "Handed in" not in one) and line == ["3 courses have no Space yet. | Make a Space for each course"]
                        and spaces_before == ["Personal Workspace"]}

    # 2. A Space for each course: ticked, with a folder for one, one left out
    note("Make a Space for each course", press(window, "Make a Space for each course", ".panel.due"))
    wait_for(window, "document.querySelector('#layer .dialog .course-row') ? 'yes' : ''", 10)
    sheet = text(window, "#layer .dialog .course-row")
    said = text(window, "#layer .dialog .dialog-body > p")
    picks.append(str(COURSE))
    note("Choose a folder for BIO 201", js(window, ROW_PRESS % (q("#layer .dialog .course-row"), q("BIO 201"), q("Choose a folder"))))
    time.sleep(0.6)
    note("untick MATH 240", js(window, TICK % (q("#layer .dialog .course-row input[type=checkbox]"), 2)))
    time.sleep(0.4)
    picture(window, "2_a_space_for_each_course", dimmed=True)
    after = text(window, "#layer .dialog .course-row")
    note("Make the Spaces", press(window, "Make the Spaces", "#layer .dialog"))
    time.sleep(0.8)
    made = store(window, """s.all('spaces').filter((one) => one.course).map((one) => ({ name: one.name, course: one.course, keeps: one.keeps || '', members: s.members(one.id).map((a) => a.name),
      folders: s.resourcesIn(one.id).map((r) => ({ name: r.name, where: r.where, may: s.allowed(r.id).map((a) => a.name) })) }))""")
    check["2. a Space for each course"] = {"sheet": sheet, "said": said, "after choosing": after, "made": made, "toast": js(window, TOAST),
                                           "holds": [one["name"] for one in made] == ["BIO 201", "ENGL 110"] and made[0]["keeps"] == str(COURSE)
                                           and made[0]["folders"] == [{"name": "BIO 201 notes", "where": str(COURSE), "may": ["Research Analyst"]}]
                                           and made[1]["folders"] == [] and all(one["members"] == ["Writer", "Research Analyst"] for one in made)
                                           and "MATH 240" in after[2] and str(COURSE) in after[0]}
    bio = store(window, "s.all('spaces').find((one) => one.name === 'BIO 201').id")

    # 3. The course's Space: what is due in it, and its Ask box
    go(window, f"space/{bio}")
    wait_for(window, "document.querySelector('.panel.asking') ? 'yes' : ''", 10)
    due_head = text(window, ".panel.due .panel-head h2")
    due_rows = text(window, ".panel.due .due-row")
    ask_head = text(window, ".panel.asking .panel-head h2")
    scroll_to(window, ".panel.due")
    picture(window, "3_course_space_due_and_ask")
    check["3. the course's Space"] = {"due": due_head, "rows": due_rows, "ask": ask_head,
                                      "holds": due_head == ["Due in BIO 201"] and len(due_rows) == 2 and all("Start on it" in one for one in due_rows) and ask_head == ["Ask BIO 201"]}

    # 4. Asked, and answered from the course's notes by the built-in model
    note("type the question", js(window, FILL % (q(".panel.asking .ask-line input"), 0, q(QUESTION))))
    began = time.time()
    note("Ask", press(window, "Ask", ".panel.asking"))
    answered = wait_for(window, f"(() => {{ const s = window.noir.store, one = s.questionsIn({q(bio)})[0]; return one && !s.runOf(one.id) && s.runsOf(one.id).length ? 'yes' : ''; }})()", 180)
    seconds = round(time.time() - began, 1)
    time.sleep(0.8)
    scroll_to(window, ".panel.asking")
    asked = store(window, f"""(() => {{ const one = s.questionsIn({q(bio)})[0]; const run = s.runsOf(one.id)[0]; const result = s.all('artifacts').find((a) => a.run === run.id);
      return {{ title: one.title, status: one.status, run: run.state, error: run.error || '', agent: s.agent(run.agent).name, answer: result ? result.text : '', state: result ? result.state : '',
        sources: result ? result.sources.map((x) => ({{ path: x.path, quote: x.quote, open: x.open }})) : [], inTasks: s.tasksIn({q(bio)}).length, outputs: s.artifactsIn({q(bio)}).length }}; }})()""")
    shown = text(window, ".panel.asking .ask-item")
    # The first play found the question counted as the agent's own: "2 tasks not started" in the side list, and the
    # question shown as its task on its block. What became of a question is said under its box, and nowhere as the agent's.
    side = [one for one in text(window, "#sidebar .side-agent .side-agent-words") if one.startswith("Research Analyst")]
    block = [one for one in text(window, ".block.agent") if "Research Analyst" in one]
    picture(window, "4_asked_and_answered")
    if asked["sources"]:
        note("Open the sentence's file", js(window, ROW_PRESS % (q(".panel.asking .ask-source"), q(""), q("Open"))))
        time.sleep(0.5)
    (MADE / "answer-from-the-window.md").write_text(f"# {QUESTION}\n\n{asked['answer']}\n", encoding="utf-8")
    check["4. asked and answered"] = {**asked, "seconds": seconds, "shown": shown, "opened": list(files_opened), "side list": side, "its block": block,
                                      "holds": answered and asked["state"] == "answer" and asked["status"] == "assigned" and asked["run"] == "done" and asked["agent"] == "Research Analyst"
                                      and asked["inTasks"] == 0 and asked["outputs"] == 0 and bool(asked["sources"]) and all(one["path"].startswith("BIO 201 notes") for one in asked["sources"])
                                      and files_opened == [asked["sources"][0]["open"]]
                                      and side == ["Research Analyst | Free | 1 task not started"] and len(block) == 1 and QUESTION[:12] not in block[0]}

    # 5. Start on it: the task form in the course's Space, its instructions fetched on that press
    mark = len(school["asked"])
    go(window, f"space/{bio}")
    note("Start on it, Lab report 3", js(window, ROW_PRESS % (q(".panel.due .due-row"), q("Lab report 3"), q("Start on it"))))
    wait_for(window, "document.querySelector('.dialog.brief .mrow') ? 'yes' : ''", 20)
    time.sleep(1.2)  # who can do it is asked of the engine a moment after the last change
    brief = {"box": js(window, "document.querySelector('.dialog.brief .brief-box').value"), "in": js(window, "(() => { const s = document.querySelector('.dialog.brief select.where'); return s.options[s.selectedIndex].text; })()"),
             "skill": text(window, ".dialog.brief .segment[aria-pressed=true]"), "materials": text(window, ".dialog.brief .mrow"), "next": text(window, ".dialog.brief .brief-foot .next"),
             "asked of Canvas": school["asked"][mark:]}
    picture(window, "5_start_on_it", dimmed=True)
    began = time.time()
    note("Start now", press(window, "Start now", ".dialog.brief .brief-foot"))
    task = store(window, "(s.all('tasks').filter((one) => one.skill && one.skill.id === 'what-it-asks').slice(-1)[0] || {}).id || ''")
    done = wait_for(window, f"(() => {{ const s = window.noir.store; return s.inReview({q(task)}) || (s.runsOf({q(task)})[0] && s.runsOf({q(task)})[0].ended) ? 'yes' : ''; }})()", 240)
    seconds = round(time.time() - began, 1)
    work = store(window, f"""(() => {{ const t = s.task({q(task)}); const run = s.runsOf(t.id)[0]; const v = s.inReview(t.id);
      return {{ status: t.status, skill: t.skill, agent: run ? s.agent(run.agent).name : '', run: run ? run.state : '', error: run ? run.error || '' : '', text: v ? v.text : '',
        material: v ? v.material.map((m) => m.name) : [], resources: s.attached(t.id).map((r) => ({{ name: r.name, kind: r.kind }})) }}; }})()""")
    (MADE / "what-it-asks-from-the-window.md").write_text(f"# What an assignment asks: Lab report 3\n\n{work['text']}\n", encoding="utf-8")
    js(window, f"window.noir.app.review({q(task)})")
    time.sleep(1.0)
    picture(window, "6_review_what_it_asks")
    note("Approve", press(window, "Approve", ".review-bar"))
    time.sleep(0.6)
    approved = store(window, f"s.task({q(task)}).status")
    instructions = [one for one in brief["asked of Canvas"] if one["path"].startswith("/api/v1/courses/1/assignments/1")]
    # The file's due line is a plain date with the time apart (the day was misread from "Tue 22 Dec 2026, 23:59"), and the result names that day only.
    due = local(2, 23, 59).astimezone()
    fetched = sorted((HOME / "NoirAgents" / "fetched" / "canvas").glob("*.txt"))
    line = fetched[0].read_text(encoding="utf-8").splitlines()[1] if fetched else ""
    import re
    month = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
    named = {int(next(g for g in found.groups() if g)) for found in re.finditer(rf"(?i)\b{month}\s+(\d{{1,2}})(?:st|nd|rd|th)?\b|\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{month}|\b20\d\d-\d\d-(\d\d)\b", work["text"])}
    check["5. Start on it"] = {"form": brief, "work": work, "seconds": seconds, "approved": approved, "due line": line, "days named": sorted(named),
                               "holds": brief["in"] == "BIO 201" and brief["skill"] == ["What an assignment asks"] and brief["box"].startswith(ASKS.ask) and "\n\nLab report 3, for BIO 201. Due " in brief["box"]
                               and any("Lab report 3 instructions" in one for one in brief["materials"]) and len(instructions) == 1 and instructions[0]["token"] == "right"
                               and all(one["method"] == "GET" for one in school["asked"]) and done and work["status"] == "review" and work["text"] != "" and approved == "completed"
                               and line == f"Due {due:%Y-%m-%d} at 23:59 (a {canvas.WEEKDAYS[due.weekday()]})" and named == {due.day}}

    # 6. Skills: a new one, a copy of Noir's own, a copy deleted, and one from another app
    note("Skills in the side list", js(window, SIDE % q("Skills")))
    wait_for(window, "document.querySelector('.row.skill') ? 'yes' : ''", 10)
    listed = text(window, ".row.skill .row-words")
    picture(window, "7_skills_page")
    note("New skill", press(window, "New skill", ".page-actions"))
    wait_for(window, "document.querySelector('#layer .dialog .check-line') ? 'yes' : ''", 10)
    js(window, FILL % (q("#layer .dialog input.input"), 0, q("Weekly reading summary")))
    js(window, FILL % (q("#layer .dialog textarea"), 0, q("Sums up the week's readings.")))
    js(window, FILL % (q("#layer .dialog textarea"), 1, q("Sum up these readings, one paragraph each, and say what to read next.")))
    js(window, TICK % (q("#layer .dialog .check-line input"), 0))
    time.sleep(0.3)
    press(window, "A list to gather", "#layer .dialog")
    js(window, FILL % (q("#layer .dialog .gather-row input"), 0, q("To read next")))
    js(window, FILL % (q("#layer .dialog .gather-row input"), 1, q("Every reading the text says is next.")))
    picture(window, "8_new_skill_form", dimmed=True)
    note("Save", press(window, "Save", "#layer .dialog .dialog-foot"))
    time.sleep(0.8)
    note("Copy What an assignment asks", js(window, ROW_PRESS % (q(".row.skill"), q("What an assignment asks"), q("Copy"))))
    time.sleep(0.5)
    note("Save the copy", press(window, "Save", "#layer .dialog .dialog-foot"))
    time.sleep(0.8)
    copies = mine_on_disk()
    note("Delete the copy", js(window, ROW_PRESS % (q(".row.skill"), q("(my copy)"), q("Delete"))))
    time.sleep(0.5)
    note("Delete, in its question", press(window, "Delete", "#layer .dialog .dialog-foot"))
    time.sleep(0.8)
    picks.append(str(OTHER))
    note("Add a skill file", press(window, "Add a skill file", ".page-actions"))
    time.sleep(1.0)
    toast = js(window, TOAST)
    after = text(window, ".row.skill .row-words")
    disk = mine_on_disk()
    check["6. skills"] = {"listed": listed, "after": after, "with the copy": sorted(copies), "on disk": sorted(disk), "toast": toast,
                          # A row's name and its "Noir's own" tag are one line of text on the page, with no space between them.
                          "holds": listed == ["Lecture notesNoir's own", "What an assignment asksNoir's own"] and sorted(copies) == ["weekly-reading-summary/SKILL.md", "what-an-assignment-asks-my-copy/SKILL.md"]
                          and sorted(disk) == ["flash-cards/SKILL.md", "weekly-reading-summary/SKILL.md"] and "noir-gather: 'To read next: Every reading the text says is next.'" in disk["weekly-reading-summary/SKILL.md"]
                          and "noir-starts: due" in copies["what-an-assignment-asks-my-copy/SKILL.md"] and "Only its SKILL.md was added." in toast
                          and (skills.SHIPPED / "what-it-asks" / "SKILL.md").read_text(encoding="utf-8").startswith("---\nname: what-it-asks\n")}

    # 7. Nothing went wrong on the page, the token is nowhere in Noir's folder, and nothing at the place was changed
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["7. what else"] = {"errors": report["errors on the page"], "token in a file": token_anywhere(), "requests that would change something": [one for one in school["asked"] if one["method"] != "GET"],
                             "holds": report["errors on the page"] == [] and token_anywhere() == [] and all(one["method"] == "GET" for one in school["asked"])}
    (MADE / "keys.json").write_text(json.dumps(keys.held), encoding="utf-8")  # the play's own note of what its password store held: made-up values, outside Noir's folder


# ------------------------------------------------------------ the same folder, opened again


def again(window):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.5)
    bio = store(window, "(s.all('spaces').find((one) => one.name === 'BIO 201') || {}).id || ''")
    go(window, f"space/{bio}")
    wait_for(window, "document.querySelector('.panel.asking .ask-item') ? 'yes' : ''", 15)
    kept = store(window, """({ spaces: s.all('spaces').filter((one) => one.course).map((one) => one.name), questions: s.all('tasks').filter((one) => one.question).length,
      answers: s.all('artifacts').filter((one) => one.state === 'answer').length, approved: s.all('tasks').filter((one) => one.status === 'completed').length })""")
    shown = text(window, ".panel.asking .ask-item")
    scroll_to(window, ".panel.asking")
    picture(window, "9_opened_again_course_space")
    go(window, "skills")
    wait_for(window, "document.querySelectorAll('.row.skill').length >= 4 ? 'yes' : ''", 10)
    listed = text(window, ".row.skill .row-words")
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["1. opened again"] = {"kept": kept, "shown": shown, "skills": listed, "errors": report["errors on the page"],
                                "holds": kept == {"spaces": ["BIO 201", "ENGL 110"], "questions": 1, "answers": 1, "approved": 1} and len(shown) == 1 and QUESTION in shown[0]
                                and sorted(listed) == sorted(["Weekly reading summary", "Flash cards", "Lecture notesNoir's own", "What an assignment asksNoir's own"])
                                and report["errors on the page"] == []}


# ------------------------------------------------------------ the window

picks, files_opened, links_opened = [], [], []
keys = MemoryKeys()
if PART == "again":
    keys.held.update(json.loads((MADE / "keys.json").read_text(encoding="utf-8")))


class Played(workspace.Bridge):
    def open_link(self, link):  # written down, not opened: the play opens nothing in the browser
        links_opened.append(link)
        return True

    def open_file(self, place):  # written down, not opened in its program
        files_opened.append(place)
        return Path(place).is_file()

    def pick(self, folder=True):  # Windows' own dialog, answered by the play
        return picks.pop(0) if picks else ""


places = Connections(keys=keys)
if PART == "first":
    connected = places.connect("canvas", "token", {"address": BASE, "token": MADE_UP})  # as step 1's form does
    report["connected before the window opened"] = {"ok": connected["ok"], "found": connected.get("found")}
bridge = Played(SavedWorkspace(saved_path()), connections=places)
bridge._runtime = Runtime(bridge._tell)
places.watch(bridge._told_places)


def play(window):
    try:
        (first if PART == "first" else again)(window)
        report["ran to its end"] = True
        report["every check holds"] = all(one.get("holds") for one in report["checks"].values())
        report["asked of the stand-in"] = school["asked"]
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
