"""The school pilot, step 3, in the real window (20 December 2026): lecture notes from a skill.

The real window, the real bridge, the real engine and built-in model, on a temporary data folder.
The lecture is the made-up one of notes_probe.py (lecture.txt here), once as a captions file with
its numbering and times and once as pasted text. Nothing of anyone's own is read, no plan is asked
anything, and the file that is written goes into a temporary folder made for this play.

Two of Windows' own dialogs are not opened, and the record says so: choosing a file and choosing a
folder. The play's bridge answers them with the made-up captions file and the temporary folder, as
a person's choice would; everything after that (what the file is, whether it can be read, where a
result would go, the writing itself) is the app's real side.

    python real_window.py            # plays both windows, one after the other, and writes real_window.json

The page's own buttons are pressed and its own boxes filled by script; no real mouse or keys. The
pictures are the window's own (PrintWindow), never a piece of the screen. The record and pictures
are put here only when both windows played to the end with every check holding.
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
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

if len(sys.argv) < 4:
    home = tempfile.mkdtemp(prefix="noir-school-step-3-")
    made = Path(tempfile.mkdtemp(prefix="noir-school-step-3-made-"))
    report = {"home": home}
    for part in ("first", "again"):
        done = subprocess.run([sys.executable, __file__, part, home, str(made)], capture_output=True, text=True, encoding="utf-8", timeout=1200)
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
    else:
        (made / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    brief = {part: {key: value for key, value in report.get(part, {}).items() if key not in ("steps", "trace")} for part in ("first", "again")}
    print(json.dumps(brief, indent=1, ensure_ascii=False))
    print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {made}")
    sys.exit(0 if whole else 1)

PART, HOME, MADE = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.agents.files import captions_text  # noqa: E402
from concierge.connections import Connections, MemoryKeys  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)
report = {"part": PART, "steps": [], "pictures": {}, "checks": {}}
q = json.dumps
LECTURE = (HERE / "lecture.txt").read_text(encoding="utf-8").strip()
DOWNLOADS, NOTES = HOME / "made-up Downloads", HOME / "made-up Course notes"  # inside the play's own temporary folder
CAPTIONS = DOWNLOADS / "Lecture 9 captions.vtt"
KEPT_NAME = "Lecture 9 captions - Lecture notes"
PASTED = "\n".join(LECTURE.split("\n")[:150])  # the lecture's first part, pasted: long enough to be read in parts


def as_captions(text: str) -> str:
    """The same words as a captions file with its numbering and times: three seconds a line."""
    rows = ["WEBVTT", ""]
    clock = lambda seconds: f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}.000"  # noqa: E731
    for at, line in enumerate(text.split("\n")):
        rows += [str(at + 1), f"{clock(at * 3)} --> {clock(at * 3 + 3)}", line, ""]
    return "\n".join(rows)


# What the captions file says, by the app's own reader: the lecture's words less one line of 20 that the made-up
# lecturer says twice in a row, which a captions file is taken to show twice and say once. The first play held the
# run to the text's own count, and that check, not the engine, was wrong.
SAID = len(captions_text(as_captions(LECTURE)).split())

# ------------------------------------------------------------ reading and pressing the page

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason)));"
PRESS = """(() => { const one = [...document.querySelectorAll(%s)].find((x) => x.innerText.trim() === %s); if (!one) return 'no such button'; if (one.disabled) return 'off'; one.click(); return 'pressed'; })()"""
BRIEF = """(() => { const t = %s, pane = document.querySelector('#layer .brief'); if (!pane) return JSON.stringify(null);
  const b = (root) => (root ? [...root.querySelectorAll('button')].map((x) => t(x) + (x.disabled ? ' (off)' : '') + (x.getAttribute('aria-pressed') === 'true' ? ' (on)' : '')) : []);
  return JSON.stringify({ skills: b(pane.querySelector('.skill-row')), about: t(pane.querySelector('.brief-from .part-quiet')), box: pane.querySelector('.brief-box').value,
    works: [...pane.querySelectorAll('.brief-mats .mrow:not(.keep)')].map((row) => t(row.querySelector('.mrow-words'))), adders: b(pane.querySelector('.dropzone')),
    keep: t(pane.querySelector('.mrow.keep .mrow-words')), keepButtons: b(pane.querySelector('.mrow.keep')),
    agents: [...pane.querySelectorAll('.fit-card')].map((card) => t(card.querySelector('.fit-words')) + (card.getAttribute('aria-pressed') === 'true' ? ' (chosen)' : '')),
    says: t(pane.querySelector('.brief-foot .next')), foot: b(pane.querySelector('.brief-foot')) }); })()""" % T
TYPE = "(() => { const box = document.querySelector('#layer .brief-box'); box.value = %s; box.dispatchEvent(new Event('input', { bubbles: true })); return 'typed'; })()"
PASTE = "(() => { const box = document.querySelector('#layer .paste-box'); if (!box) return 'no box'; box.value = %s; return 'filled'; })()"
REVIEW = """(() => { const t = %s; const bar = document.querySelector('.review-bar'); if (!bar) return JSON.stringify(null);
  return JSON.stringify({ title: t(bar.querySelector('.review-title h1')), by: t(bar.querySelector('.review-by')), status: t(bar.querySelector('.status')),
    bar: [...bar.querySelectorAll('button')].map((x) => t(x) + (x.disabled ? ' (off)' : '')), keep: t(bar.querySelector('.review-keep')), note: t(bar.querySelector('.review-note')),
    tabs: [...document.querySelectorAll('.review-tools button')].map((x) => t(x)), opens: (document.querySelector('.review-main .prose') || { innerText: '' }).innerText.slice(0, 600),
    headings: [...document.querySelectorAll('.review-main .prose h3')].map((h) => t(h)), points: document.querySelectorAll('.review-main .prose li').length }); })()""" % T
RUN = """(() => { const s = window.noir.store, run = s.runsOf(%s)[0]; if (!run) return JSON.stringify(null);
  return JSON.stringify({ state: run.state, way: run.way || '', seconds: run.seconds || 0, cause: run.cause || '', error: run.error || '', stages: (run.stages || []).map((one) => one.label),
    steps: (run.steps || []).map((step) => step.text), words: (run.text || '').split(/\\s+/).filter(Boolean).length, lead: (run.text || '').split('\\n\\n')[0],
    read: ((run.coverage || {}).sources || []).map((one) => [one.name, one.read, one.words, one.parts || 0]), plan: run.plan || null }); })()"""
TASK = """(() => { const s = window.noir.store, one = s.task(%s); if (!one) return JSON.stringify(null); const all = s.artifactsOf(one.id);
  return JSON.stringify({ title: one.title, status: one.status, skill: one.skill || null, goesWith: s.attached(one.id).map((x) => [x.name, x.kind]),
    versions: all.map((x) => ({ state: x.state, parts: x.parts || 0, kept: x.kept ? { path: x.kept.path, also: x.kept.also } : null })) }); })()"""
SPACE = """(() => { const s = window.noir.store, one = window.noir.starter.home(); return JSON.stringify({ id: one.id, name: one.name, keeps: one.keeps || '',
  folders: s.resourcesIn(one.id).filter((x) => x.kind === 'folder').map((x) => [x.name, x.where || (x.shipped ? '(comes with Noir)' : '')]),
  writerMayUse: s.access(one.id, window.noir.starter.agentOf('writer').id).map((x) => x.name) }); })()"""
NEWEST = "(() => { const s = window.noir.store, mine = s.tasksIn(window.noir.starter.home().id).filter((one) => one.skill); return mine.length ? mine[mine.length - 1].id : ''; })()"
LIVE = """(() => { const s = window.noir.store, run = s.runsOf(%s)[0]; if (!run || run.ended) return '';
  const noting = (run.steps || []).filter((step) => step.stage === 'parts' && /^Noting part/.test(step.text)); return noting.length >= %d && run.text ? 'yes' : ''; })()"""
OPS = """(() => { const t = %s; return JSON.stringify({ nodes: [...document.querySelectorAll('.node')].map((n) => t(n.querySelector('.node-label')) + ': ' + n.className.replace('node ', '')),
  draft: (document.querySelector('.live-draft') || { innerText: '' }).innerText.slice(0, 160), side: [...document.querySelectorAll('.side-agent')].map((a) => t(a)) }); })()""" % T
TOAST = "(() => { const box = document.getElementById('toast'); return box && !box.hidden ? box.innerText.trim() : ''; })()"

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
        time.sleep(0.25)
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


def note(what, seen):
    report["steps"].append({"what": what, "seen": seen})
    return seen


def press(window, where, label, wait=0.6):
    pressed = js(window, PRESS % (q(where), q(label)))
    time.sleep(wait)
    return pressed


def run_to_its_end(window, task, seconds=420):
    wait_for(window, "(() => { const runs = window.noir.store.runsOf(%s); return runs.length && runs[0].ended ? 'yes' : ''; })()" % q(task), seconds)
    time.sleep(0.8)
    return got(window, RUN % q(task))


def in_folder():
    return sorted(path.name for path in NOTES.iterdir()) if NOTES.is_dir() else None


def saved():
    time.sleep(1.0)  # the page saves a moment after a change
    return json.loads(saved_path().read_text(encoding="utf-8"))


# ------------------------------------------------------------ the first window


def first(window, asked):
    check = report["checks"]
    DOWNLOADS.mkdir(), NOTES.mkdir()
    CAPTIONS.write_text(as_captions(LECTURE), encoding="utf-8")
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.2)
    report["opened on"] = js(window, "window.noir.app.route()")
    space = got(window, SPACE)

    # 1. the Brief, from the Space's own line: the skills are offered, and one brings its words and says what it does
    js(window, f"window.noir.app.go({q('space/' + space['id'])})")
    time.sleep(0.8)
    js(window, "document.querySelector('.askbar').click()")
    wait_for(window, "document.querySelector('#layer .brief .skill-row') ? 'yes' : ''", 10)
    before = note("the Brief as it opens", got(window, BRIEF))
    chose = press(window, "#layer .brief .skill-row button", "Lecture notes")
    brief = note("the Brief with the skill chosen", got(window, BRIEF))
    picture(window, "1_brief_skill", dimmed=True)
    check["1. the Brief offers the skill"] = {"offered": before["skills"], "pressed": chose, "box": brief["box"][:60], "about": brief["about"], "keep": brief["keep"], "keep buttons": brief["keepButtons"],
                                              "holds": before["skills"] == ["Your own words (on)", "Lecture notes"] and before["keep"] == "" and brief["skills"] == ["Your own words", "Lecture notes (on)"]
                                              and brief["box"].startswith("Make study notes from this lecture.") and "read a part at a time" in brief["about"]
                                              and brief["keep"].startswith("No folder is chosen yet.") and brief["keepButtons"] == ["Choose a folder", "Don’t keep a file"]}

    # 2. the captions file, chosen: what it is is the app's real side's answer, and who can do it the engine's
    chose = press(window, "#layer .brief .dropzone button", "Choose files", 1.2)
    wait_for(window, "(() => { const next = document.querySelector('#layer .brief-foot .next'); return next && /starts at once/.test(next.innerText) ? 'yes' : ''; })()", 10)
    folder = press(window, "#layer .brief .mrow.keep button", "Choose a folder", 0.8)
    brief = note("the Brief with the file and the folder", got(window, BRIEF))
    picture(window, "2_brief_file_and_folder", dimmed=True)
    check["2. a captions file and a folder"] = {"pressed": [chose, folder], "works from": brief["works"], "keep": brief["keep"], "agents": brief["agents"], "says": brief["says"], "foot": brief["foot"],
                                                "asked of the stand-in dialogs": dict(asked), "in the folder": in_folder(), "the Space's folder yet": got(window, SPACE)["keeps"],
                                                "holds": len(brief["works"]) == 1 and "Lecture 9 captions.vtt" in brief["works"][0] and str(NOTES) in brief["keep"] and "Nothing is written before that." in brief["keep"]
                                                and any("Writer" in one and "(chosen)" in one for one in brief["agents"]) and "Start now" in brief["foot"] and in_folder() == []
                                                and got(window, SPACE)["keeps"] == "" and asked == {"files": 1, "folder": 1}}

    # 3. started: every part is told as it is noted, and the notes are drawn as they come
    started = press(window, "#layer .brief-foot button", "Start now", 1.0)
    task = js(window, NEWEST)
    wait_for(window, LIVE % (q(task), 2), 120)
    live = note("the run while it works", got(window, RUN % q(task)))
    picture(window, "3_space_noting_parts")
    js(window, "window.noir.app.go('operations')")
    time.sleep(0.9)
    ops = note("Operations while it works", got(window, OPS))
    picture(window, "4_operations_noting_parts")
    run = note("the run at its end", run_to_its_end(window, task))
    about = note("the task at its end", got(window, TASK % q(task)))
    noting = [step for step in run["steps"] if step.startswith("Noting part")]
    check["3. the lecture is read whole, part by part"] = {
        "pressed": started, "state": run["state"], "seconds": run["seconds"], "stages": run["stages"], "steps": run["steps"], "read": run["read"], "lead": run["lead"], "words": run["words"],
        "while it worked": {"steps so far": live["steps"], "words so far": live["words"], "Operations": ops}, "task": about, "in the folder": in_folder(),
        "holds": started == "pressed" and run["state"] == "review" and run["stages"] == ["Read what goes with the task", "Note each part", "Put the notes in order"]
        and len(noting) >= 5 and noting == [f"Noting part {at} of {len(noting)}" for at in range(1, len(noting) + 1)] and run["steps"][-1] == f"Put the notes of {len(noting)} parts in order"
        and run["read"] == [["Lecture 9 captions.vtt", "whole", SAID, len(noting)]] and run["lead"].startswith(f"Lecture 9 captions.vtt was read whole, in {len(noting)} parts.")
        and live["words"] > 0 and any(node.startswith("Note each part: running") for node in ops["nodes"]) and bool(ops["draft"])
        and about["skill"]["id"] == "lecture-notes" and about["skill"]["keeps"] == "file" and about["versions"] == [{"state": "review", "parts": len(noting), "kept": None}]
        and in_folder() == [] and run["plan"] is None}

    # 4. the review: the whole place is said before the press, and nothing is in the folder until it
    js(window, f"window.noir.app.review({q(task)})")
    wait_for(window, "(() => { const line = document.querySelector('.review-keep'); return line && /Nothing is written until you press it/.test(line.innerText) ? 'yes' : ''; })()", 10)
    review = note("the review before the press", got(window, REVIEW))
    picture(window, "5_review_before_the_press")
    target = NOTES / f"{KEPT_NAME}.md"
    check["4. the review says where it would go"] = {"bar": review["bar"], "keep": review["keep"], "tabs": review["tabs"], "headings": len(review["headings"]), "points": review["points"], "in the folder": in_folder(),
                                                     "holds": review["bar"][-5:] == ["Send back", "Approve without saving", "Approve and save", "Change the folder", "Only the result"]
                                                     and review["keep"].startswith(f"Approve and save writes {target}, and Lecture 9 captions.vtt beside it. Nothing is written until you press it.")
                                                     and review["tabs"] == [] and len(review["headings"]) >= 5 and review["points"] > 20 and in_folder() == []}

    # 5. Approve and save: one file of notes under the name that was said, the captions beside it, and the task approved
    pressed = press(window, ".review-bar button", "Approve and save", 0.2)
    wait_for(window, f"(() => {{ const t = {TOAST}; return /Approved and saved/.test(t) ? 'yes' : ''; }})()", 10)
    toast = js(window, TOAST)
    time.sleep(0.6)
    after = note("the review after the press", got(window, REVIEW))
    picture(window, "6_review_kept")
    about, where = got(window, TASK % q(task)), got(window, SPACE)
    written = target.read_text(encoding="utf-8") if target.is_file() else ""
    if written:
        (MADE / "kept-notes-from-the-window.md").write_text(written, encoding="utf-8")
    check["5. Approve and save"] = {"pressed": pressed, "toast": toast, "in the folder": in_folder(), "the file opens": written[:160], "task": about, "space": where, "bar": after["bar"], "keep": after["keep"],
                                    "holds": pressed == "pressed" and in_folder() == ["Lecture 9 captions - Lecture notes.md", "Lecture 9 captions.vtt"]
                                    and written.startswith(f"# {KEPT_NAME}\n\nLecture 9 captions.vtt was read whole, in ") and "*Written by Writer in Noir on " in written and written.rstrip().endswith("from Lecture 9 captions.vtt.*")
                                    and (NOTES / "Lecture 9 captions.vtt").read_bytes() == CAPTIONS.read_bytes() and CAPTIONS.is_file()
                                    and about["status"] == "completed" and about["versions"][0]["state"] == "approved" and about["versions"][0]["kept"] == {"path": str(target), "also": [str(NOTES / "Lecture 9 captions.vtt")]}
                                    and where["keeps"] == str(NOTES) and ["made-up Course notes", str(NOTES)] in where["folders"] and "made-up Course notes" not in where["writerMayUse"]
                                    and toast.startswith(f"Approved and saved as {target}.") and after["keep"].startswith(f"Kept as {target}") and "Open it" in after["bar"] and "Approve and save" not in after["bar"]}

    # 6. the other way in, and no file: the lecture's words pasted, "Don't keep a file", and a plain Approve at the end
    js(window, f"window.noir.app.go({q('space/' + space['id'])})")
    time.sleep(0.8)
    js(window, "document.querySelector('.askbar').click()")
    wait_for(window, "document.querySelector('#layer .brief .skill-row') ? 'yes' : ''", 10)
    press(window, "#layer .brief .skill-row button", "Lecture notes")
    opened = got(window, BRIEF)
    press(window, "#layer .brief .dropzone button", "Paste text")
    filled = js(window, PASTE % q(PASTED))
    press(window, "#layer .brief .paste-row button", "Add this text", 1.0)
    no_file = press(window, "#layer .brief .mrow.keep button", "Don’t keep a file")
    wait_for(window, "(() => { const next = document.querySelector('#layer .brief-foot .next'); return next && /starts at once/.test(next.innerText) ? 'yes' : ''; })()", 10)
    brief = note("the second Brief: pasted text, no file", got(window, BRIEF))
    picture(window, "7_brief_pasted_no_file", dimmed=True)
    press(window, "#layer .brief-foot button", "Start now", 1.0)
    second = js(window, NEWEST)
    run = note("the second run at its end", run_to_its_end(window, second))
    js(window, f"window.noir.app.review({q(second)})")
    time.sleep(1.0)
    review = note("the second review", got(window, REVIEW))
    picture(window, "8_review_no_file")
    approved = press(window, ".review-bar button", "Approve", 0.8)
    about = got(window, TASK % q(second))
    noting = [step for step in run["steps"] if step.startswith("Noting part")]
    check["6. pasted text, and no file kept"] = {"the Brief opened saying": opened["keep"], "filled": filled, "pressed": no_file, "works from": [one[:80] for one in brief["works"]], "keep": brief["keep"],
                                                 "run": {key: run[key] for key in ("state", "seconds", "stages", "read", "lead", "words")}, "parts": len(noting), "bar": review["bar"], "keep line": review["keep"],
                                                 "approved": approved, "task": about, "in the folder": in_folder(),
                                                 "holds": str(NOTES) in opened["keep"] and filled == "filled" and len(brief["works"]) == 1 and "you pasted" in brief["works"][0]
                                                 and brief["keep"].startswith("No file will be kept.") and second != task and run["state"] == "review" and len(noting) >= 2
                                                 and run["read"] == [["Pasted text", "whole", len(PASTED.split()), len(noting)]] and review["bar"][-2:] == ["Send back", "Approve"] and review["keep"] == ""
                                                 and approved == "pressed" and about["status"] == "completed" and about["skill"]["keeps"] == "" and about["versions"][0]["kept"] is None
                                                 and in_folder() == ["Lecture 9 captions - Lecture notes.md", "Lecture 9 captions.vtt"]}

    # 7. what is on disk, and no error on the page
    disk = saved()
    tasks = [one for one in disk["tasks"] if one.get("skill")]
    kept = [one.get("kept", {}).get("path") for one in disk["artifacts"] if one.get("kept")]
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["7. saved with the workspace, and no error on the page"] = {"tasks from a skill": [[one["title"], one["status"], one["skill"]["keeps"]] for one in tasks], "kept": kept,
                                                                     "space keeps": [one.get("keeps") for one in disk["spaces"] if one.get("keeps")], "errors": report["errors on the page"],
                                                                     "holds": len(tasks) == 2 and kept == [str(target)] and [one.get("keeps") for one in disk["spaces"] if one.get("keeps")] == [str(NOTES)]
                                                                     and report["errors on the page"] == []}
    report["dialogs answered by the play"] = dict(asked)


# ------------------------------------------------------------ the same folder, opened again


def again(window, asked):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.5)
    report["opened on"] = js(window, "window.noir.app.route()")
    space = got(window, SPACE)
    ids = got(window, "JSON.stringify(window.noir.store.tasksIn(window.noir.starter.home().id).filter((one) => one.skill).map((one) => one.id))")
    first_task, second = got(window, TASK % q(ids[0])), got(window, TASK % q(ids[1]))
    target = NOTES / f"{KEPT_NAME}.md"
    js(window, f"window.noir.app.review({q(ids[0])})")
    time.sleep(1.0)
    review = note("the first review, opened again", got(window, REVIEW))
    picture(window, "9_opened_again_review")
    run = got(window, RUN % q(ids[0]))
    check["1. opened again"] = {"space": space, "first": first_task, "second": second, "bar": review["bar"], "keep": review["keep"], "run": {key: run[key] for key in ("state", "stages", "read")},
                                "in the folder": in_folder(),
                                "holds": space["keeps"] == str(NOTES) and first_task["versions"][0]["kept"]["path"] == str(target) and first_task["versions"][0]["parts"] >= 5 and first_task["status"] == "completed"
                                and second["versions"][0]["kept"] is None and second["skill"]["keeps"] == "" and review["keep"].startswith(f"Kept as {target}") and "Open it" in review["bar"]
                                and run["stages"] == ["Read what goes with the task", "Note each part", "Put the notes in order"] and in_folder() == ["Lecture 9 captions - Lecture notes.md", "Lecture 9 captions.vtt"]}
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["2. no error on the page, and nothing was asked or written"] = {"errors": report["errors on the page"], "dialogs": dict(asked), "holds": report["errors on the page"] == [] and asked == {"files": 0, "folder": 0}}


# ------------------------------------------------------------ the window


class Played(workspace.Bridge):
    """The real bridge, but for Windows' own two dialogs, which no script can press: the play answers them
    as a person's choice would, with the made-up captions file and the temporary folder, and counts each asking."""

    asked = {"files": 0, "folder": 0}

    def pick_files(self) -> list:
        self.asked["files"] += 1
        return [str(CAPTIONS)]

    def pick(self, folder: bool = True) -> str:
        self.asked["folder"] += 1
        return str(NOTES)


bridge = Played(SavedWorkspace(saved_path()), connections=Connections(keys=MemoryKeys()))  # no password store is touched, and the plans are a practice run's: nothing is asked of one
bridge._runtime = Runtime(bridge._tell)


def play(window):
    try:
        (first if PART == "first" else again)(window, bridge.asked)
        report["every check holds"] = all(one.get("holds") for one in report["checks"].values())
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
webview.start(play, window)
if not report.get("every check holds") and not report.get("error"):
    report["error"] = "the window was closed before the play ended"
(MADE / f"real_window_{PART}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
