"""An instructor's PDF on the Assignments page, in the real window (24 December 2026).

The user: "if I connect to gradescope or canvas it will click into those assignments and download pdf file of questions or
bring the questions from it and display it on Noir. The question displayment should be same as the questions on website".
This play opens a practice window and photographs what was built for it: a problem set whose PDF its instructor attached at
Gradescope, each question a picture of it with the box for its answer under it; the same with a draft in the boxes; what it
asks whole; the offer to bring PDFs in, for a user whose yes was given before Noir did that, pressed once; and two smaller sizes.

A practice window, put together the way `python -m concierge.ui.workspace --practice` puts it together: the real page, the
real bridge, and a practice Connections, each place connected by the call the page's own sheet makes. The made-up PDF ships
with the app, and the engine cuts its pictures as it would any other's. Nothing is fetched, no browser is touched, nothing is
kept and the computer's password store is never opened. The data folder is a temporary one.

No model and no plan is asked anything: this play's bridge answers a start with the events the real engine tells for a draft
whose plan is a stand-in (the one tests/test_drafting.py uses). The answers in it were worked out by hand.

The window is asked for its own picture at each screen (PrintWindow, never a piece of the screen). A picture is kept only
when it is in the page's own colours. Links are written down, not opened.

    python evals/school/papers/real_window.py     # writes real_window.json and its pictures here, only if every check holds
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
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
HOME = Path(tempfile.mkdtemp(prefix="noir-papers-home-"))
MADE = Path(tempfile.mkdtemp(prefix="noir-papers-made-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace  # noqa: E402
from concierge.connections import gradescope  # noqa: E402
from tests.test_drafting import Seeing, asked, drafted, part  # noqa: E402

SAMPLE = REPO / "concierge" / "ui" / "workspace" / "samples" / "papers" / "problem-set-10.pdf"
PARTS = [part("1", "det A = 2(3 · 2 − 1 · 1) − 1(1 · 2 − 1 · 0) + 0 = 2 · 5 − 2 = 8.\n\nThe determinant is not 0, so A has an inverse.", "the matrix in question 1"),
         part("2", "(a) Loop 1: 2I₁ + 6(I₁ − I₂) = 12. Loop 2: 6(I₂ − I₁) + 3I₂ = 0. So M has the rows (8, −6) and (−6, 9), and b = (12, 0).\n\n(b) I₁ = 3 A and I₂ = 2 A.", "the circuit drawn in question 2"),
         part("3", "The line's direction is u = (2, 1), so uᵀu = 5 and P has the rows (4/5, 2/5) and (2/5, 1/5). Multiplied by itself it gives the same rows, so P² = P.", "the formula given in question 3"),
         part("4", "Two equal rows make the determinant 0, because swapping them changes its sign and changes nothing else. P from question 3 has no inverse for another reason: it sends every vector across the line to 0.",
              "question 3", "", True, "Your course may want the reason put in terms of row reduction.")]
LABELS = ["1", "2", "3", "4"]
_writer = Seeing(form={"parts": PARTS, "note": "Check question 4 against how your course explains it."})
_, _, EVENTS = drafted(asked([{"name": "problem-set-10.pdf", "kind": "file", "where": str(SAMPLE), "allowed": True}], draft={"questions": LABELS}), writer=_writer)

OWN = {(14, 14, 16), (10, 10, 12), (21, 21, 24), (29, 29, 34)}  # the page's own grounds (noir.css: --bg, --side-bg, --surface, --raised)
report = {"pictures": {}, "checks": {}, "seen": {}}
q = json.dumps
closed = threading.Event()
links = []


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
  const box = (node) => { const at = node.getBoundingClientRect(); return [Math.round(at.left), Math.round(at.top), Math.round(at.width), Math.round(at.height)]; };
  const images = [...document.querySelectorAll(".cw-main img")];
  const main = document.querySelector(".cw-main");
  return { route: window.noir.app.route(), open: text(document.querySelector(".cw-detail .cw-top-what h2")), tabs: [...document.querySelectorAll(".cw-tab")].map((one) => text(one) + (one.classList.contains("on") ? " (on)" : "")),
    questions: [...document.querySelectorAll(".cw-main .cw-qa")].map((row) => ({ pictures: row.querySelectorAll("img").length, says: row.querySelector("img") ? row.querySelector("img").alt.replace(/\\s+/g, " ").slice(0, 60) : "", answer: text(row.querySelector(".cw-part .prose") || row.querySelector(".cw-part")).slice(0, 80), sure: text(row.querySelector(".cw-sure")) })),
    images: images.map(box), whole: images.every((one) => one.complete && one.naturalWidth > 0), across: images.every((one) => one.getBoundingClientRect().right <= main.getBoundingClientRect().right + 1), waiting: document.querySelectorAll(".site-paper.wait").length,
    files: all(".cw-main .cw-file"), quiet: all(".cw-main .part-quiet"), offers: all(".cw-offer"), card: all(".conn .fact"),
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


def open_thing(window, title):
    js(window, f"""(() => {{ const noir = window.noir; const item = noir.coursework.things(noir.connections.told()).find((one) => one.title === {q(title)});
      noir.coursework.open(item.id); noir.app.go("coursework"); noir.app.render(); }})()""")
    time.sleep(0.5)



def look(window):
    check("the page is ready", wait_for(window, "Boolean(window.noir && window.noir.store && window.noir.store.isReady())"))
    js(window, "window.__errors = []; window.addEventListener('error', (event) => window.__errors.push(String(event.message))); window.addEventListener('unhandledrejection', (event) => window.__errors.push(String(event.reason)));")
    wait_for(window, "Boolean(window.noir.connections.told())")
    time.sleep(0.6)
    js(window, """window.__set = null; (async () => {
      const api = window.pywebview.api, noir = window.noir;
      await api.connect("canvas", "browser", { agreed: true });
      const done = await api.connect("gradescope", "check", { agreed: true });
      noir.connections.heard(done.listing);
      for (const course of noir.courses.missing()) noir.courses.make(course, "");
      window.__set = { ok: Boolean(done && done.ok) };
    })(); true""")
    wait_for(window, "Boolean(window.__set)")
    check("both places connect", got(window, "JSON.stringify(window.__set)")["ok"])
    wait_for(window, 'document.getElementById("toast").hidden', seconds=12)

    # 1. The problem set whose PDF its instructor attached: each question as it looks on the page, with the box for its answer.
    began = time.time()
    open_thing(window, "Problem set 10")
    wait_for(window, 'document.querySelectorAll(".cw-main .cw-qa img").length === 4 && [...document.querySelectorAll(".cw-main img")].every((one) => one.complete)')
    report["seconds until its pictures stood there"] = round(time.time() - began, 2)
    first = seen(window, "questions")
    check("it opens on its questions, each a picture of the PDF with an empty box under it", first["open"] == "Problem set 10" and first["tabs"] == ["What it asks", "Questions (on)"] and [one["pictures"] for one in first["questions"]] == [1, 1, 1, 1]
          and all("hasn't answered" in one["answer"] for one in first["questions"]) and first["whole"] and first["waiting"] == 0, first["questions"])
    check("every picture is inside its column", first["across"] and not first["wide"], first["images"])
    picture(window, "1-each-question-as-it-looks", 0.35)

    # 2. The answers, each under its question.
    js(window, """(() => { const { store, starter } = window.noir; store.updateAgent(starter.agentOf("writer").id, { model: "codex:practice-model", on: { name: "A made-up model", plan: "your ChatGPT plan", company: "OpenAI" } }); window.noir.app.render(); })()""")
    time.sleep(0.4)
    press(window, "Answer them", ".cw-main")
    wait_for(window, 'Boolean(document.querySelector("dialog, .layer .pane, .dialog"))', seconds=5)
    time.sleep(0.5)
    report["seen"]["what the yes says"] = got(window, 'JSON.stringify((document.querySelector("#layer") || document.body).textContent.replace(/\\s+/g, " ").slice(-900))')
    press(window, "Draft it", "body")
    wait_for(window, 'document.querySelectorAll(".cw-main .cw-qa .prose").length === 4')
    time.sleep(0.6)
    drafted_ = seen(window, "answered")
    check("the yes said the pages go as pictures", "The pages of problem-set-10.pdf go as pictures too, so its formulas and drawings are seen." in json.dumps(report["seen"]["what the yes says"]), report["seen"]["what the yes says"][-500:])
    check("each answer stands under its own question", [one["answer"][:12] for one in drafted_["questions"]] == [one["answer"].replace("\n\n", " ")[:12] for one in PARTS] and [one["sure"] for one in drafted_["questions"]] == ["Sure", "Sure", "Sure", "Unsure"], drafted_["questions"])
    picture(window, "2-answered-under-each-question", 0.3)
    js(window, 'document.querySelectorAll(".cw-main .cw-qa")[1].scrollIntoView({ block: "start" }); true')
    time.sleep(0.4)
    picture(window, "3-the-circuit-and-its-answer", 0.3)

    # 3. What it asks, whole.
    js(window, '[...document.querySelectorAll(".cw-tab")].find((one) => one.textContent.trim() === "What it asks").click(); true')
    time.sleep(0.6)
    whole_ = seen(window, "what it asks")
    check("what it asks shows the paper whole, and says which file it is and who attached it", len(whole_["images"]) == 5 and "The questions are from problem-set-10.pdf, which your instructor attached on Gradescope." in whole_["quiet"] and any(one.startswith("problem-set-10.pdf") for one in whole_["files"]),
          {"files": whole_["files"], "quiet": whole_["quiet"]})
    picture(window, "4-what-it-asks", 0.3)

    # 4. Smaller windows.
    js(window, '[...document.querySelectorAll(".cw-tab")].find((one) => one.textContent.trim() === "Questions").click(); true')
    sizes = {}
    for width, height in ((1100, 760), (720, 640)):
        window.resize(width, height)
        time.sleep(0.9)
        js(window, 'document.querySelectorAll(".cw-main .cw-qa")[1].scrollIntoView({ block: "start" }); true')
        time.sleep(0.3)
        at = seen(window, f"sizes {width}x{height}")
        sizes[f"{width}x{height}"] = not at["wide"] and at["across"] and at["whole"]
        picture(window, f"5-at-{width}-by-{height}", 0.2)
    check("in a smaller window a question is drawn smaller and nothing runs off the side", all(sizes.values()), sizes)
    window.resize(*workspace.open_size(workspace._work_area())[2:])
    time.sleep(0.8)

    # 5. A user whose yes was given before Noir brought PDFs in: said on Home, and one press does it.
    places = bridge._places()
    places._state["gradescope"].pop("terms_agreed")
    places._state["gradescope"].pop("papers", None)
    js(window, "(async () => { window.noir.connections.heard(await window.pywebview.api.connections()); })(); true")
    time.sleep(0.6)
    go(window, "home")
    offered = seen(window, "home, offered")
    says = gradescope.CONSENT
    check("Home says once what Noir can now also bring in, with one button", offered["offers"] == [says.grew + says.grow], offered["offers"])
    js(window, 'document.querySelector(".cw-offer").scrollIntoView({ block: "center" }); true')
    time.sleep(0.3)
    picture(window, "6-home-offers-to-bring-them-in")
    press(window, says.grow)
    wait_for(window, '!document.querySelector(".cw-offer")', seconds=8)
    go(window, "connections")
    after = seen(window, "after the yes")
    check("pressed, it is gone, and the card says what was brought in", after["offers"] == [] and any(one.startswith("PDFs brought in") and "1 assignment" in one for one in after["card"]), [one for one in after["card"] if "PDF" in one])
    check("no error on the page, and nothing was opened in a browser", not got(window, "JSON.stringify(window.__errors)") and links == [], {"links": links, "errors": got(window, "JSON.stringify(window.__errors)")})


class Played(workspace.Bridge):
    """A practice run's bridge, but that a link is written down, not opened."""

    def open_link(self, link):
        links.append(link)
        return True

    def runtime(self):
        return {"connected": True, "why": "", "model": "a stand-in"}

    def fit(self, briefs):
        return [{"fit": "yes", "way": "text", "why": "", "line": "", "needs": ""} for _ in briefs]

    def start(self, brief):
        """The start a draft's button makes, answered with the engine's own events for the made-up draft."""
        report["seen"]["the brief"] = {"resources": [{key: str(value)[-40:] for key, value in one.items()} for one in brief["resources"]], "draft": brief.get("draft")}

        def tell():
            for event in EVENTS:
                self._window.evaluate_js(f"window.noir.store.heard({q({**event, 'run': brief['run']})})")

        threading.Timer(0.3, tell).start()
        return {"ok": True, "way": "text"}


bridge = Played(SavedWorkspace(None))  # a practice run, as --practice makes it: its Connections and its plans are a practice's own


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
webview.start(play, window)

whole = bool(report.get("ran to its end")) and all(one["holds"] for one in report["checks"].values()) and all(one["kept"] for one in report["pictures"].values())
report["every check holds"] = whole
if whole:
    for old in HERE.glob("*.png"):
        old.unlink()
    for file in sorted(MADE.glob("*.png")):
        shutil.copyfile(file, HERE / file.name)
    (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"fails": {name: one for name, one in report["checks"].items() if not one["holds"]}, "sizes": {name: one["size"] for name, one in report["seen"].items() if name.startswith("sizes")}}, indent=1, ensure_ascii=False)[:6000])
print(json.dumps({"checks": {name: one["holds"] for name, one in report["checks"].items()}, "pictures": {name: one["kept"] for name, one in report["pictures"].items()}, "set up": report.get("set up"), "error": report.get("error"), "trace": report.get("trace")}, indent=1, ensure_ascii=False)[:9000])
print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {MADE}")
shutil.rmtree(HOME, ignore_errors=True)
sys.exit(0 if whole else 1)
