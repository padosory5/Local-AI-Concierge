"""A term's lectures read Panopto's own way, in the real window (24 December 2026).

The user, asked which way Noir should read their Panopto lectures: "Panopto's own way". This play opens the real window on a
temporary data folder and goes through what was built for it: a course's page that says its recordings are at a place not yet
connected; the form, with the school's Panopto found in the courses read already; the one sign-in; each course's folder found by
itself with nobody choosing; the one course two folders fit, asked about; a course's lectures listed on its page; notes of one made
on the press, by the real engine and the built-in model; a question answered from the lectures; a new lecture told on Home; and
two smaller sizes.

The course site is the practice run's made-up one, handed over as the helper in the browser hands one over. Panopto is the stand-in
of tests/test_lectures.py, inside this program: it refuses what Panopto's own description doesn't allow. Nothing leaves this
computer. Noir's password store is memory, and where Noir would open the user's browser the address is written down and this play
asks what a browser would. The two lectures with words were written for this play.

The window is asked for its own picture at each screen (PrintWindow, never a piece of the screen). A picture is kept only when it
is in the page's own colours.

    python evals/school/lectures/real_window.py     # writes real_window.json and its pictures here, only if every check holds
"""
import ctypes
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
HOME = Path(tempfile.mkdtemp(prefix="noir-lectures-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-lectures-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.browser import Helper, MemoryRegistry  # noqa: E402
from concierge.browser.host import Host  # noqa: E402
from concierge.connections import Connections, MemoryKeys, canvas_whole, panopto, terms  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.plans import Plans  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace  # noqa: E402
from tests.test_lectures import BIO, MATH, MATH_TOO, School  # noqa: E402
from tests.test_panopto import CLIENT_ID, CLIENT_SECRET, CODE, Reply, browser, free_port, lecture  # noqa: E402

STAND_IN = "practice.hosted.panopto.com"  # where the made-up courses' own menus say their recordings are
NOW = datetime.now(timezone.utc)
TERM = terms.practice_names(NOW)[0]
OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
report = {"pictures": {}, "checks": {}, "seen": {}, "answers": {}}
q = json.dumps
closed = threading.Event()
opened = []

TRANSPORT = """Good morning, everyone, let's get started with membrane transport.
Last time we looked at what the membrane is made of, and today is about what gets across it.
Small molecules with no charge, like oxygen and carbon dioxide, pass straight through the lipid layer.
That is simple diffusion, and it needs no protein and no energy.
Water is small but polar, so most of it goes through channels called aquaporins.
One aquaporin lets through about 3 billion water molecules a second.
Ions like sodium and potassium can't cross on their own, because the inside of the membrane is oily.
Facilitated diffusion means going down the gradient through a protein, still with no energy spent.
Active transport means going against the gradient, and that always costs energy.
The one you must know is the sodium potassium pump.
Each turn of the pump moves 3 sodium ions out and 2 potassium ions in, and it spends 1 molecule of ATP.
So with every turn the inside loses one positive charge, which is why the inside of the cell is negative.
In a resting nerve cell that comes to about minus 70 millivolts.
A cell spends roughly a quarter of its ATP on this one pump, and a nerve cell up to two thirds.
Now a worked example, because this comes up on the quiz.
Say a pump turns 100 times a second, how many sodium ions leave in a minute?
It is 100 turns times 3 ions, that is 300 a second, times 60 seconds, so 18,000 sodium ions.
Secondary active transport uses the sodium gradient the pump has built to bring in something else, like glucose.
The gut takes up glucose this way, with 2 sodium ions for each glucose.
That is why rehydration drinks hold both salt and sugar.
For things too big for any channel the cell folds its membrane around them, and that is endocytosis.
Quiz 7 is next Tuesday, and it covers lectures 17 to 19 only.
Please read chapter 7, sections 1 to 4, before Friday.
Office hours this week move to Wednesday at 3 in room 214."""
CELL = """Today is a tour of the cell, from the outside in.
The nucleus holds the DNA, and the ribosomes read its copies to make proteins.
A human cell has about 10 million ribosomes.
Mitochondria make most of the ATP, and they have a small circle of DNA of their own.
The lab report on microscopes is due on Monday at noon."""


def srt(text):
    clock = lambda at: f"00:{at * 4 // 60:02d}:{at * 4 % 60:02d},000"  # noqa: E731
    return "\r\n".join(f"{at + 1}\r\n{clock(at)} --> {clock(at + 1)}\r\n{line}\r\n" for at, line in enumerate(text.split("\n")))


class Panopto(School):
    """The tests' made-up Panopto at the school's own address, with each lecture's own words."""

    def __init__(self):
        super().__init__()
        self.base, self.says = f"https://{STAND_IN}", {}

    def __call__(self, method, url, headers=None, params=None, data=None, cookies=None):
        ident = parse_qs(urlsplit(url).query).get("id", [""])[0]
        if ident in self.says:
            self.captions = srt(self.says[ident])
        return super().__call__(method, url, headers, params, data, cookies)

    def put_up(self, folder, name, ago, minutes=50, says=""):
        ident = self.record(folder, name, 0, minutes, captions=bool(says))
        made = lecture(ident, name, minutes, 0, base=self.base, **({} if says else {"captions": None}))
        made["StartTime"] = (NOW - ago).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.lectures[ident] = dict(made, FolderDetails={"Id": folder, "Name": self.names[folder]})
        self.says[ident] = says
        return ident


door = Panopto().folder(BIO, f"BIO 201 {TERM}").folder(MATH, f"MATH 240 {TERM}: Section videos").folder(MATH_TOO, f"MATH 240 {TERM}: Class recordings")
days = lambda n: timedelta(days=n)  # noqa: E731
for at, name in enumerate(("Osmosis", "Diffusion", "Cell walls", "Lipids", "Proteins")):
    door.put_up(BIO, f"Lecture {13 + at}: {name}", days(15 - 2 * at), 48 + at, f"Today is about {name.lower()}.\nWe will come back to it before the midterm.")
door.put_up(BIO, "Lecture 18: A tour of the cell", days(4), 51, CELL)
door.put_up(BIO, "Lecture 19: Membrane transport", days(2), 50, TRANSPORT)
door.put_up(BIO, "Lecture 20: Signals at the membrane", timedelta(hours=20), 47)
door.put_up(MATH, "Section 6", days(3), 45, "Section words."), door.put_up(MATH_TOO, "Class 14: Integration by parts", days(2), 50, "Class words.")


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


def check(name, holds, seen=None):
    report["checks"][name] = {"holds": bool(holds), **({"seen": seen} if seen is not None else {})}


SEEN = """JSON.stringify((() => {
  const text = (node) => (node ? node.textContent.trim().replace(/\\s+/g, " ") : "");
  const all = (pick) => [...document.querySelectorAll(pick)].map(text);
  return { route: window.noir.app.route(), title: text(document.querySelector(".cw-detail h2")) || text(document.querySelector("#content h1")), heads: all(".cw-main > .cw-head"), top: all(".lec-top"),
    rows: [...document.querySelectorAll(".lec")].map((row) => [...row.children].map(text)), more: all(".lec-more"), card: all(".conn .conn-list"), news: [...document.querySelectorAll(".news-row")].map((row) => [...row.children].map(text)),
    say: text(document.querySelector(".h-say")), cut: [...document.querySelectorAll(".lec > span, .lec .btn")].some((one) => one.getBoundingClientRect().right > document.querySelector("#content").getBoundingClientRect().right + 1),
    errors: window.__errors || [], wide: document.documentElement.scrollWidth > document.documentElement.clientWidth, size: [window.innerWidth, window.innerHeight] };
})())"""


def seen(window, name):
    report["seen"][name] = got(window, SEEN)
    return report["seen"][name]


def go(window, where):
    js(window, f"window.noir.app.go({q(where)})")
    time.sleep(0.9)


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name, share=0.5):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Kept only when it is in the page's own colours:
    where white paper lies on the page, a smaller `share` of it is the page's own ground."""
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
    for _ in range(50):  # the window's size is waited for: taken too soon, a picture was only its title bar's buttons
        user.GetWindowRect(handle, ctypes.byref(rect))
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if width >= 600 and height >= 400:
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
    small = image.resize((160, 100), Image.NEAREST)
    dots = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
    own = sum(1 for dot in dots if dot in OWN) / len(dots)
    keep = bool(drawn) and own > share
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "size": [width, height], "share in the page's own colours": round(own, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")
    return keep





def press(window, words, within="#content"):
    """Press the first button that says exactly these words, as a click on it."""
    return js(window, f"""(() => {{ const node = [...document.querySelectorAll({q(within)} + " button")].find((one) => one.innerText.trim() === {q(words)} && !one.disabled);
      if (node) node.click(); return Boolean(node); }})()""")


def to_course(window, name="BIO 201"):
    js(window, f"window.noir.coursework.toCourse({{ name: {q(name)} }})")
    time.sleep(0.8)


def dialog(window):
    return got(window, """JSON.stringify((() => { const box = document.querySelector("#layer"); const text = (node) => node.textContent.trim().replace(/\\s+/g, " ");
      return { says: text(box), fields: [...box.querySelectorAll(".field")].map((one) => [text(one.querySelector(".field-label")), one.querySelector("input") ? one.querySelector("input").value : "", one.querySelector("input") ? one.querySelector("input").type : ""]),
        fits: [...box.querySelectorAll("button")].every((one) => one.getBoundingClientRect().bottom <= window.innerHeight), ticks: [...box.querySelectorAll("input[type=checkbox]")].map((one) => one.checked) }; })())""")


def type_in(window, at, value):
    """What a person types into one box of the open form."""
    js(window, f"""(() => {{ const box = [...document.querySelectorAll("#layer .field input")][{at}]; box.value = {q(value)}; box.dispatchEvent(new Event("input", {{ bubbles: true }})); }})()""")


def quiet(window):
    wait_for(window, 'document.getElementById("toast").hidden', seconds=12)


def ran(window, title, seconds=150):
    """The run of the task of this title, once it is over."""
    code = f"""(() => {{ const store = window.noir.store; const task = store.all("tasks").filter((one) => one.title === {q(title)}).pop(); if (!task) return ""; const run = store.runsOf ? store.runsOf(task.id)[0] : store.all("executions").filter((one) => one.task === task.id).pop();
      return run && run.ended ? JSON.stringify({{ state: run.state, text: run.text, seconds: run.seconds, sources: run.sources, error: run.error }}) : ""; }})()"""
    end = time.time() + seconds
    while time.time() < end:
        said = js(window, code)
        if said:
            return json.loads(said)
        time.sleep(0.4)
    return {"state": "never ended", "text": ""}


def look(window):
    check("the page is ready", wait_for(window, "Boolean(window.noir && window.noir.store && window.noir.store.isReady())"))
    js(window, "window.__errors = []; window.addEventListener('error', (event) => window.__errors.push(String(event.message))); window.addEventListener('unhandledrejection', (event) => window.__errors.push(String(event.reason))); true")
    wait_for(window, "Boolean(window.noir.connections.told())")
    js(window, "window.noir.starter.skipAll(); for (const course of window.noir.courses.missing()) window.noir.courses.make(course, ''); true")
    time.sleep(0.8)

    # 1. Before it is connected: the course's own menu leads there, and its page says so.
    to_course(window)
    before = seen(window, "not connected")
    check("a course whose recordings are at a place not connected says so, at the foot of its page", before["heads"][-1:] == ["Lectures"] and "isn't connected" in before["top"][0], before["top"])
    check("and nothing was asked of it", door.asked == [])

    # 2. The form: the school's own address filled in, the steps numbered, and what the sign-in also does said on it.
    press(window, "Connect Panopto")
    time.sleep(0.8)
    form = report["seen"]["the form"] = dialog(window)
    check("the form has the school's Panopto from the courses read, and fits the window", [one[1] for one in form["fields"]] == [STAND_IN, "", ""] and form["fields"][2][2] == "password" and form["fits"] and "Found in your Canvas courses." in form["says"], form)
    picture(window, "1-the-form", 0.1)  # the page behind a sheet is dimmed: only the sheet is in the page's own colours
    type_in(window, 1, CLIENT_ID), type_in(window, 2, CLIENT_SECRET)
    press(window, "Sign in to Panopto", "#layer")
    wait_for(window, "document.querySelector('#content') !== null", 2)
    end = time.time() + 10
    while not opened and time.time() < end:
        time.sleep(0.1)
    state = parse_qs(urlsplit(opened[-1]).query)["state"][0]
    browser(f"http://127.0.0.1:{panopto.PORT}/redirect?code={CODE}&state={state}")

    # 3. Each course's folder found by itself, and the one two folders fit asked about.
    began = time.time()
    found = wait_for(window, """(() => { const told = window.noir.connections.told(); const one = told.connections.find((each) => each.key === "panopto").state;
      return one.connected && !one.finding && (one.follows || []).some((each) => each.course === "BIO 201" && !each.busy && each.count === 7) && one.looked.length === 3; })()""", 40)
    report["seconds until the courses' folders were found and their captions here"] = round(time.time() - began, 1)
    go(window, "connections")
    js(window, """[...document.querySelectorAll(".conn")].find((one) => one.textContent.includes("Panopto")).scrollIntoView({ block: "start" }); true""")
    quiet(window)
    card = seen(window, "the card")
    check("with one sign-in and nothing chosen, the course's folder was found and its captions fetched", found and any(one.startswith("BIO 201") and "8 lectures" in one for one in card["card"]), card["card"])
    check("a course two folders fit is asked about, and one with none is said to have none", any(one.startswith("MATH 240") and "could be" in one for one in card["card"]) and any(one.startswith("ENGL 110") and "no folder named for it" in one for one in card["card"]))
    picture(window, "2-the-card", 0.4)

    # 4. The course's page.
    to_course(window)
    page = seen(window, "the course's page")
    check("the course's page leads with its lectures, newest first, the earlier ones folded", page["heads"][0] == "Lectures" and [one[1] for one in page["rows"]] == ["Lecture 20: Signals at the membrane", "Lecture 19: Membrane transport", "Lecture 18: A tour of the cell", "Lecture 17: Proteins", "Lecture 16: Lipids"]
          and [one[3] for one in page["rows"][:2]] == ["No captions yet", "Make notes"] and page["more"] == ["3 earlier lectures"], page["rows"])
    space = got(window, """JSON.stringify((() => { const store = window.noir.store; const space = store.all("spaces").find((one) => one.course && one.course.name === "BIO 201"); return store.resourcesIn(space.id).map((one) => [one.name, store.allowed(one.id).map((who) => who.name)]); })())""")
    check("its folder is in the course's Space, for the reader of documents alone", space == [["Lectures \u00b7 Panopto", ["Research Analyst"]]], space)
    picture(window, "3-the-courses-lectures")
    to_course(window, "MATH 240")
    press(window, "Choose")
    wait_for(window, 'document.querySelectorAll("#layer input[type=checkbox]").length > 1', 8)
    time.sleep(0.5)
    sheet = report["seen"]["which folder"] = dialog(window)
    check("choosing ticks none of the folders it could not tell apart", len(sheet["ticks"]) >= 2 and not any(sheet["ticks"][:2]), sheet)
    picture(window, "4-which-folder", 0.1)
    js(window, """[...document.querySelectorAll("#layer .course-row")].find((one) => one.textContent.includes("Class recordings")).querySelector("input").click(); true""")
    press(window, "Read them", "#layer")
    wait_for(window, '[...document.querySelectorAll(".lec")].length === 1', 15)
    chosen = seen(window, "MATH 240, chosen")
    check("the chosen folder's lectures are listed", [one[1] for one in chosen["rows"]] == ["Class 14: Integration by parts"] and chosen["rows"][0][3] == "Make notes", chosen["rows"])
    quiet(window)

    # 5. Notes of one lecture, on the press, by the real engine and the built-in model.
    to_course(window)
    js(window, """[...document.querySelectorAll(".lec")].find((one) => one.textContent.includes("Lecture 19")).querySelector("button").click(); true""")
    time.sleep(0.8)
    making = seen(window, "being noted")
    done = ran(window, "Notes on Lecture 19: Membrane transport")
    report["answers"]["the notes"] = done
    said = done["text"]  # counted by its words alone: nobody judged the notes here
    held = {name: any(way in said for way in ways) for name, ways in {"3 sodium out": ("3 sodium", "three sodium", "3 Na"), "2 potassium in": ("2 potassium", "two potassium", "2 K"), "one ATP": ("1 molecule of ATP", "1 ATP", "one ATP", "one molecule of ATP"), "minus 70": ("70",), "18,000": ("18,000", "18000"),
            "quiz 7 on Tuesday": ("Quiz 7",), "chapter 7": ("hapter 7",), "office hours Wednesday": ("Wednesday",)}.items()}
    report["seen"]["what the notes hold"] = held
    check("while they are made the lecture says so", any("Making notes" in one[3] for one in making["rows"]), making["rows"][:2])
    check("the notes were made from that lecture alone and hold what it said", done["state"] in ("done", "finished", "review") and sum(held.values()) >= 6, {"state": done["state"], "held": held})
    time.sleep(0.6)
    quiet(window)
    ready = seen(window, "the notes ready")
    check("then it leads to them", ready["rows"][1][3] == "Read the notes", ready["rows"][1])
    picture(window, "5-notes-ready")
    press(window, "Read the notes")
    time.sleep(1)
    picture(window, "6-the-notes", 0.4)
    check("and they wait for the user's reading", str(got(window, "window.noir.app.route()")).startswith("review/"))

    # 6. A question answered from the course's lectures.
    js(window, """(() => { const { store } = window.noir; const space = store.all("spaces").find((one) => one.course && one.course.name === "BIO 201"); store.ask(space.id, "How many sodium ions does the pump move out with each turn, and what does it cost?"); return true; })()""")
    answer = ran(window, "How many sodium ions does the pump move out with each turn, and what does it cost?")
    report["answers"]["the question"] = answer
    check("a question is answered from the lectures, with the lecture it rests on", ("3" in answer["text"] or "three" in answer["text"].lower()) and "ATP" in answer["text"] and "Lecture 19" in json.dumps(answer["sources"]), answer)

    # 7. A new lecture, told on Home.
    door.put_up(BIO, "Lecture 21: Cell signalling", timedelta(minutes=30), 49)
    to_course(window)
    js(window, """document.querySelector('.lec-top .icon-btn').click(); true""")
    wait_for(window, 'document.querySelector(".lec") && document.querySelector(".lec").textContent.includes("Lecture 21")', 15)
    go(window, "home")
    quiet(window)
    home = seen(window, "home")
    check("a lecture put up since the last look is new on Home", home["news"] and home["news"][0][0] == "Lecture 21: Cell signalling was recorded" and "no captions yet" in home["news"][0][1], home["news"])
    picture(window, "7-new-on-home")

    # 8. Smaller windows.
    sizes = {}
    to_course(window)
    for width, height in ((1100, 760), (720, 640)):
        window.resize(width, height)
        time.sleep(0.9)
        js(window, 'document.querySelector(".lec").scrollIntoView({ block: "center" }); true')
        time.sleep(0.4)
        at = seen(window, f"sizes {width}x{height}")
        sizes[f"{width}x{height}"] = not at["wide"] and not at["cut"]
        picture(window, f"8-at-{width}-by-{height}", 0.4)
    check("in a smaller window nothing of a lecture's row runs off the side", all(sizes.values()), sizes)

    # 9. What was asked of the place, and where its secrets are.
    asked = [one for one in door.asked if "/oauth2/" not in one["url"]]
    everywhere = " ".join(file.read_text(encoding="utf-8", errors="replace") for file in HOME.rglob("*") if file.is_file() and file.suffix in (".json", ".srt", ".txt", ".md"))
    report["asked of the place"] = {"in all": len(asked), "searches": [one["params"]["searchQuery"] for one in asked if "/folders/search" in one["url"]], "lectures' captions": sum(1 for one in asked if "GenerateSRT" in one["url"])}
    check("everything asked was a GET, and each lecture's captions were fetched once", all(one["method"] == "GET" for one in asked) and len({one["url"] for one in asked if "GenerateSRT" in one["url"]}) == report["asked of the place"]["lectures' captions"], report["asked of the place"])
    check("the client's secret and the passes are in no file and nowhere on the page", CLIENT_SECRET not in everywhere and "made-up-pass" not in everywhere and "made-up-renewing" not in everywhere and CLIENT_SECRET not in js(window, "document.documentElement.outerHTML"))
    check("no error on the page, and only the sign-in was opened", not got(window, "JSON.stringify(window.__errors)") and len(opened) == 1 and opened[0].startswith(f"https://{STAND_IN}/Panopto/oauth2/connect/authorize"), got(window, "JSON.stringify(window.__errors)"))


class Played(workspace.Bridge):
    """The window's real bridge, but that an address is written down, not opened."""

    def open_link(self, link):
        opened.append(link)
        return True


def course_site():
    """The made-up course site, read whole: handed over as the helper in the browser hands one over."""
    made, _ = canvas_whole.practice(NOW)
    stamp = NOW.strftime("%Y-%m-%dT%H:%M:%SZ")
    host = Host(DATA / "school", lambda message: None, clock=lambda: stamp)
    host.hear({"type": "hello", "version": "0.4.0", "sites": [{"site": made["site"], "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
    for one in made["courses"]:
        host.hear({"type": "course", "site": made["site"], "course": one})
    host.hear({"type": "read", "site": made["site"], "kind": "canvas", "listed": [one["id"] for one in made["courses"]]})


DATA = HOME / "NoirAgents"
DATA.mkdir(parents=True)
panopto.PORT = free_port()  # the sign-in comes back to a port of this play's own
bridge = Played(SavedWorkspace(DATA / "workspace.json"))
bridge._plans = Plans(practice=True)  # no plan's app is started
bridge._runtime = Runtime(bridge._tell, plans=bridge._plans)
places = bridge._connections = Connections(path=DATA / "connections.json", keys=MemoryKeys(), get=door, helper=Helper(DATA / "school", registry=MemoryRegistry(), here=True, python="python"))
course_site()
assert places.connect("canvas", "browser", {"agreed": True})["ok"]
places.watch(bridge._told_places)


def play(window):
    try:
        look(window)
        report["ran to its end"] = True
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
window.events.closed += places.stop
webview.start(play, window)

whole = bool(report.get("ran to its end")) and all(one["holds"] for one in report["checks"].values()) and all(one["kept"] for one in report["pictures"].values())
report["every check holds"] = whole
if whole:
    for old in HERE.glob("[1-9]-*.png"):
        old.unlink()
    for file in sorted(MADE.glob("*.png")):
        shutil.copyfile(file, HERE / file.name)
    (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False).replace(json.dumps(str(HOME))[1:-1], "<home>"), encoding="utf-8")
print(json.dumps({"fails": {name: one for name, one in report["checks"].items() if not one["holds"]}}, indent=1, ensure_ascii=False)[:6000])
print(json.dumps({"checks": {name: one["holds"] for name, one in report["checks"].items()}, "pictures": {name: one["kept"] for name, one in report["pictures"].items()}, "error": report.get("error"), "trace": report.get("trace")}, indent=1, ensure_ascii=False))
if not whole:
    (MADE / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {MADE}")
shutil.rmtree(HOME, ignore_errors=True)
sys.exit(0 if whole else 1)
