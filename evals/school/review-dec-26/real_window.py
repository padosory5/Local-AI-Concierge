"""What the review of 26 December 2026 changed that is seen in the window, in the real window.

A made-up student with three made-up courses. BIO 201's syllabus bans AI answers in a list under "You may NOT:". MATH 240 has the same
"Homework 5" as BIO 201 in the same week, asked in two questions. ENGL 110's only work is weeks old and one thing of it was never handed in.
Home, the course list and the rule are looked at; a question is typed while the page is drawn again ten times a second, as it is while an
answer is written; Homework 5 is drafted (the made-up plan answers question 1 in two pieces, with a power in code and prices for each unit),
checked, and its hand-in sheet opened; and the workspace is made too big to save, and small enough again.

Real here: the window, the page, the bridge, the connections, the engine's own drafting and checks, and the built-in model that reads the
rule. Made up: the student, the courses, the school (handed over as the browser's helper hands one over) and the plan's answers. The data
folder is a temporary one, the password store is memory, and nothing is opened in a browser or copied. The window, its pictures (PrintWindow,
never a piece of the screen) and the pressing are evals/school/ai-rules/real_window.py's.

    python evals/school/review-dec-26/real_window.py [--look]      # writes real_window.json and the pictures here, only if every check holds
"""
import importlib.util
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rules_window", HERE.parent / "ai-rules" / "real_window.py")
rw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rw)
rw.HERE = HERE
from concierge.ui.workspace import saved  # noqa: E402

MEET = "<p>We meet twice a week and most of the time goes to what you noticed. Office hours are after class on Tuesdays, and you can write to me any day but Sunday.</p>"
BANNED = MEET + "<h3>Honesty</h3><p>You may NOT:</p><ul><li>Share your lab notebook.</li><li>Use ChatGPT to write your answers.</li><li>Post the exams.</li></ul>"
ASKED = "<ol><li>Write the distance from the origin as one line of code, and say what it costs to run it at the prices in class.</li><li>Say when the formula fails.</li></ol>"
rw.DRAFT = [{"part": "1a", "answer": "```py\nd = (x**2 + y**2)**0.5\n```"}, {"part": "1b", "answer": "The price ($/unit) falls while the cost ($/unit) rises, so $n-1$ runs are enough."}, {"part": "2", "answer": "It fails when 2x + 3 = 11 has no answer in the range."}]


def hand_over():
    made, _ = rw.canvas_whole.practice(datetime.now(timezone.utc))
    site, term = made["site"], {key: made["courses"][0][key] for key in ("term", "term_start", "term_end")}

    def work(ident, course, name, when, asks, handed=False):
        return {"id": str(ident), "name": name, "description": asks, "due_at": rw.day(when), "points_possible": 10, "submission_types": ["online_text_entry"], "allowed_attempts": -1, "locked_for_user": False,
                "html_url": f"{site}/courses/{course}/assignments/{ident}", "submission": {"workflow_state": "submitted", "submitted_at": rw.day(when)} if handed else {"workflow_state": "unsubmitted", **({"missing": True} if when < 0 else {})}}

    courses = [("1", "Cells", "BIO 201", BANNED, [work(11, 1, "Homework 5", 3, "<p>Draw what you saw and name its parts.</p>")]), ("2", "Linear Algebra", "MATH 240", MEET, [work(21, 2, "Homework 5", 2, ASKED), work(22, 2, "Homework 4", -3, "<p>As in class.</p>")]),
               ("3", "Writing and the Short Story", "ENGL 110", MEET, [work(31, 3, "Essay 1", -30, "<p>Two pages.</p>"), work(32, 3, "Essay 0", -40, "<p>One page.</p>", True)])]
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    host = rw.Host(rw.DATA / "school", lambda message: None, clock=lambda: stamp)
    host.hear({"type": "hello", "version": rw.SHIPPED, "sites": [{"site": site, "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
    for ident, name, code, syllabus, rows in courses:
        host.hear({"type": "course", "site": site, "course": {"id": ident, "name": name, "code": code, **term, "weighted": False, "syllabus": syllabus, "modules": [], "enrollments": [], "groups": [{"id": f"{ident}1", "name": "Homework", "weight": 0, "assignments": rows}]}})
    host.hear({"type": "read", "site": site, "kind": "canvas", "listed": [one[0] for one in courses]})


SEEN = """JSON.stringify((() => {
  const text = (node) => (node ? node.innerText.trim().replace(/\\s+/g, " ") : "");
  const all = (pick) => [...document.querySelectorAll(pick)].map(text);
  const pane = document.querySelector("#layer .dialog"), box = pane ? pane.getBoundingClientRect() : null;
  return { say: text(document.querySelector("#content .h-say")), week: text(document.querySelector("#content .h-week")), notice: all("#content .notice"), foot: text(document.querySelector("#sidebar .side-foot")),
    courses: [...document.querySelectorAll(".cw-course-head")].map((one) => [text(one.querySelector(".cw-course")), text(one.querySelector(".cw-course-says"))]), groups: all(".cw-group"),
    title: text(document.querySelector(".cw-detail h2")), quote: all(".air q"), parts: [...document.querySelectorAll(".cw-qa")].map((one) => [...one.querySelectorAll(".cw-part")].map((each) => text(each).slice(0, 90))), flags: all(".cw-flag"),
    dialog: pane ? { title: text(pane.querySelector("h2")), rows: [...pane.querySelectorAll(".course-name")].map(text), foot: [...pane.querySelectorAll(".dialog-foot button")].map(text), paper: [...pane.querySelectorAll(".hin-paper > *")].map(text),
      inside: box.top >= 0 && box.bottom <= innerHeight && box.left >= 0 && box.right <= innerWidth } : null,
    errors: window.__errors || [], wide: document.documentElement.scrollWidth > document.documentElement.clientWidth, size: [innerWidth, innerHeight] };
})())"""

# A question typed letter by letter, as a keyboard types it, while the page is drawn again ten times a second.
TYPED = """(() => { const wanted = "Which part is hardest to see?", find = () => [...document.querySelectorAll(".cw-ask input")].find((one) => !one.disabled);
  const box = find(); if (!box) return "no box"; box.focus(); window.__typed = null; let at = 0, drawn = 0, kept = 0; const first = box;
  const again = setInterval(() => { drawn += 1; window.noir.app.render(); }, 100);
  const type = setInterval(() => { if (at < wanted.length) { if (document.activeElement && document.activeElement.matches(".cw-ask input")) kept += 1; document.execCommand("insertText", false, wanted[at]); at += 1; return; }
    clearInterval(type); clearInterval(again); window.__typed = JSON.stringify({ wanted, value: find().value, drawn, letters: at, kept, anew: find() !== first }); }, 60);
  return "typing"; })()"""


def press_in(window, label, where):
    return rw.press(window, label, where)


def play(window, bridge):
    rw.wait_for(window, "window.noir && window.noir.app && window.noir.connections.told() ? 'yes' : ''")
    rw.js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message)))")
    rw.js(window, "window.noir.starter.skipAll()")
    rw.go(window, "home")
    home = rw.seen(window, "home")
    rw.picture(window, "1-home")
    rw.check("Two courses' Homework 5 are told apart, and what is overdue is said", "Homework 5 in MATH 240 is due " in home["week"] and "Homework 5 in BIO 201" in home["week"] and "overdue" in home["week"], home["week"])
    rw.go(window, "coursework")
    rw.time.sleep(0.8)
    listed = rw.seen(window, "the list")
    rw.picture(window, "2-the-list")
    says = dict(listed["courses"])
    rw.check("A course that lacks work from weeks ago says so", says.get("ENGL 110", "").startswith("1 not handed in"), listed["courses"])
    rw.js(window, "window.noir.courses.sheet('ENGL 110')")
    rw.time.sleep(0.5)
    sheet = rw.seen(window, "one Space")
    rw.picture(window, "3-one-space", 0.03)
    rw.check("The course with only older work can be given a Space, and only it is offered", sheet["dialog"]["rows"] == ["ENGL 110"] and sheet["dialog"]["foot"][-1] == "Make the Space", sheet["dialog"])
    press_in(window, "Make the Space", "#layer .dialog")
    rw.js(window, "for (const one of window.noir.courses.missing()) window.noir.courses.make(one, '')")
    rw.wait_for(window, "(window.noir.rules.told() || { courses: [] }).courses.some((one) => one.course === 'BIO 201' && !one.reading) ? 'yes' : ''", 60)
    rw.js(window, "window.noir.coursework.about({ source: 'canvas', course: 'BIO 201' }); window.noir.app.render()")
    rw.wait_for(window, "document.querySelector('.cw-course-page .air') ? 'yes' : ''")
    rw.time.sleep(0.5)
    rule = rw.seen(window, "the rule")
    rw.picture(window, "4-the-rule")
    rw.check("A ban written as a list is shown with the line it hangs from", rule["quote"] and rule["quote"][0].startswith("You may NOT: Use ChatGPT to write your answers."), rule["quote"])

    # A question typed while the page is drawn again and again.
    writer = rw.got(window, "JSON.stringify((window.noir.store.all('agents').find((one) => one.capabilities.includes('text')) || {}).id)")
    rw.js(window, f"window.noir.store.updateAgent({rw.q(writer)}, {{ model: {rw.q(rw.KEY)}, on: {{ name: {rw.q(rw.ON['model'])}, plan: {rw.q(rw.ON['plan'])}, company: {rw.q(rw.ON['company'])} }} }})")
    maths = rw.got(window, "JSON.stringify(window.noir.connections.told().due.items.find((one) => one.title === 'Homework 5' && one.course === 'MATH 240').id)")
    rw.js(window, f"window.noir.app.noticed({rw.q(maths)})")
    rw.wait_for(window, "document.querySelector('.cw-ask input') ? 'yes' : ''")
    rw.time.sleep(1.0)
    rw.js(window, TYPED)
    rw.wait_for(window, "window.__typed ? 'yes' : ''", 30)
    typed = rw.got(window, "window.__typed")
    rw.report["seen"]["typed"] = typed
    rw.picture(window, "5-typed-while-drawn")
    rw.check("Every letter typed while the page was drawn again is in the box, and the cursor never left it", typed["value"] == typed["wanted"] and typed["kept"] == typed["letters"] and typed["drawn"] >= 10 and typed["anew"], typed)

    # Drafted, checked, and what would be handed in.
    rw.js(window, "(() => { const all = document.querySelectorAll('.cw-tabs button'); all[1].click(); })()")
    rw.time.sleep(0.5)
    before = rw.got(window, "window.noir.store.all('executions').length")
    pressed = rw.press(window, "Answer them", ".cw-main")
    rw.time.sleep(0.6)
    rw.js(window, "(() => { const all = [...document.querySelectorAll('#layer .dialog-foot button')]; if (all.length) all[all.length - 1].click(); })()")
    run = rw.answered(window, before)
    rw.report["seen"]["the run"] = run
    drafted = rw.seen(window, "the draft")
    rw.picture(window, "6-the-draft")
    rw.check("One press drafted it, by the engine's own account", pressed == "pressed" and run["error"] == "" and rw.report["asked of the made-up plan"] == 1, run)
    rw.check("Two pieces under the first question and one under the second, and nothing called a wrong sum", [len(one) for one in drafted["parts"]] == [2, 1] and not any("comes to" in one for one in drafted["flags"]), [drafted["parts"], drafted["flags"]])
    rw.press(window, "I've checked it", ".cw-main")
    rw.press(window, "Hand it in", ".cw-main")
    rw.wait_for(window, "document.querySelector('#layer .hin-paper') ? 'yes' : ''")
    rw.time.sleep(0.8)
    goes = rw.seen(window, "what goes")
    rw.picture(window, "7-what-goes", 0.03)
    paper = " ".join(goes["dialog"]["paper"])
    rw.check("What would be handed in keeps its power and its prices, headed as it was asked", "x**2 + y**2" in paper and "($/unit) falls while the cost ($/unit) rises" in paper and "```" not in paper and paper.index("Question 1a") < paper.index("Question 1b") < paper.index("Question 2"), goes["dialog"])
    rw.check("The sheet is inside the window", goes["dialog"]["inside"])
    rw.press(window, "Not now", "#layer .dialog")

    # Too big to be kept, and small enough again.
    most = saved.MAX_BYTES
    saved.MAX_BYTES = 10
    rw.go(window, "home")
    rw.js(window, "window.noir.store.createSpace({ name: 'One too many' })")
    rw.wait_for(window, "document.querySelector('#content .notice') ? 'yes' : ''", 10)
    full = rw.seen(window, "not saved")
    rw.picture(window, "8-not-saved")
    rw.check("What can't be saved is said on Home and in the side list", full["notice"] == ["Your last changes couldn't be saved on this computer. Noir tries again at your next one."] and "Not saved" in full["foot"], [full["notice"], full["foot"]])
    saved.MAX_BYTES = most
    rw.js(window, "window.noir.store.createSpace({ name: 'Room again' })")
    rw.time.sleep(1.5)
    again = rw.seen(window, "saved again")
    kept = rw.read_json(saved.saved_path(), {})
    rw.check("Once there is room it is saved, all of it, and nothing more is said", again["notice"] == [] and {"One too many", "Room again"} <= {one["name"] for one in kept.get("spaces", [])}, [again["notice"], len(kept.get("spaces", []))])
    window.resize(1000, 700)
    rw.time.sleep(1.0)
    small = rw.seen(window, "smaller")
    rw.picture(window, "9-smaller")
    rw.check("Nothing runs off the side at a smaller size, and no error on the page", not small["wide"] and not small["errors"] and not any(isinstance(one, dict) and (one.get("wide") or one.get("errors")) for one in rw.report["seen"].values()), small["size"])


rw.SEEN, rw.hand_over, rw.play = SEEN, hand_over, play
if __name__ == "__main__":
    sys.exit(rw.main())
