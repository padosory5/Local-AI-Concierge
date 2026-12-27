"""A break between two quarters, and an assignment ignored, in the real window (27 December 2026).

A made-up student with three made-up autumn courses and two winter ones. In the last days of autumn two assignments were missed: one is
ignored from its row on Home, found under Ignored on the Assignments page, and taken back from there. Then the school closes the quarter:
Home lists no assignment and says why, the Assignments page has only what winter has posted, and autumn is one press away with its grades.
Then winter begins, and only winter's courses are listed.

Real here: the window, the page, the bridge and the connections. Made up: the student, the courses and the school, handed over three times
as the browser's helper hands one over. No model and no plan is asked anything. The data folder is a temporary one, the password store is
memory, and nothing is opened in a browser. The window, its pictures (PrintWindow, never a piece of the screen) and the pressing are
evals/school/ai-rules/real_window.py's. Its two terms are named for the winter this was made in, with days counted from the day it is run.

    python evals/school/break-and-ignore/real_window.py [--look]      # writes real_window.json and the pictures here, only if every check holds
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

SITE = "https://canvas.practice.example"
SYLLABUS = "<p>We meet twice a week, and office hours are after class on Tuesdays.</p>"


def hand_over(stage="going"):
    """The school as it stands: `going` in autumn's last days, `over` once it has closed the quarter, `winter` once the next has begun."""
    autumn = {"term": "Autumn 2026", "term_start": rw.day(-452), "term_end": rw.day(4 if stage == "going" else -1), **({} if stage == "going" else {"over": True})}
    winter = {"term": "Winter 2027", "term_start": rw.day(-1 if stage == "winter" else 8), "term_end": rw.day(84)}

    def work(ident, course, name, when, state="", score=None, out_of=20):
        mine = {"workflow_state": "graded", "submitted_at": rw.day(when), "score": score} if score is not None else {"workflow_state": "submitted", "submitted_at": rw.day(when)} if state == "in" else {"workflow_state": "unsubmitted", **({"missing": True} if when < 0 else {})}
        return {"id": str(ident), "name": name, "description": "<p>As in class.</p>", "due_at": rw.day(when), "points_possible": out_of, "submission_types": ["online_upload"], "html_url": f"{SITE}/courses/{course}/assignments/{ident}", "submission": mine}

    courses = [("1", "Cells", "BIO 201", autumn, (91.4, "A-"), [work(11, 1, "Lab report 3", -3), work(12, 1, "Lab report 2", -12, score=18), work(13, 1, "Pre-lab questions 4", 2)]),
               ("2", "Linear Algebra", "MATH 240", autumn, (89.9, "B+"), [work(21, 2, "Problem set 9", -5), work(22, 2, "Problem set 8", -13, score=19), work(23, 2, "Problem set 10", 3)]),
               ("3", "Writing and the Short Story", "ENGL 110", autumn, (93.0, "A"), [work(31, 3, "Essay draft", -9, "in"), work(32, 3, "Final essay", 1)]),
               ("4", "Electronics", "ELEC 110", winter, None, [work(41, 4, "Syllabus questions", 5), work(42, 4, "Homework 1", 12)]), ("5", "What We Know", "PHIL 101", winter, None, [work(51, 5, "Reading response 1", 10)])]
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    host = rw.Host(rw.DATA / "school", lambda message: None, clock=lambda: stamp)
    host.hear({"type": "hello", "version": rw.SHIPPED, "sites": [{"site": SITE, "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
    for ident, name, code, term, stands, rows in courses:
        mine = [{"type": "student", **({"computed_current_score": stands[0], "computed_current_grade": stands[1], "computed_final_score": stands[0], "computed_final_grade": stands[1]} if stands else {})}]
        # What was still to come when autumn was going was handed in and marked by the time it was closed.
        rows = rows if stage == "going" else [{**one, "due_at": rw.day(-6), "submission": {"workflow_state": "graded", "submitted_at": rw.day(-6), "score": 17}} if term is autumn and one["due_at"] > stamp else one for one in rows]
        host.hear({"type": "course", "site": SITE, "course": {"id": ident, "name": name, "code": code, **term, "weighted": False, "syllabus": SYLLABUS, "modules": [], "enrollments": mine, "groups": [{"id": f"{ident}1", "name": "Homework", "weight": 0, "assignments": rows}]}})
    host.hear({"type": "read", "site": SITE, "kind": "canvas", "listed": [one[0] for one in courses]})


SEEN = """JSON.stringify((() => {
  const text = (node) => (node ? node.innerText.trim().replace(/\\s+/g, " ") : "");
  const all = (pick) => [...document.querySelectorAll(pick)].map(text);
  return { say: text(document.querySelector("#content .h-say")), week: text(document.querySelector("#content .h-week")), rows: all("#content .due-title > span:first-child"), empty: text(document.querySelector("#content .panel.due .empty")), badge: text(document.querySelector("#content .panel.due .badge")),
    side: text(document.querySelector(".home-stand")), news: all("#content .news-what"), term: text(document.querySelector(".cw-term")), heads: [...document.querySelectorAll(".cw-term-head")].map((one) => one.textContent), courses: [...document.querySelectorAll(".cw-course-head")].map((one) => [text(one.querySelector(".cw-course")), text(one.querySelector(".cw-course-says")), text(one.querySelector(".cw-grade"))]),
    groups: [...document.querySelectorAll(".cw-group")].map((one) => one.textContent), names: all(".cw-title"), title: text(document.querySelector(".cw-detail h2")), acts: all(".cw-acts button"), detail: all(".cw-detail p"), toast: text(document.querySelector("#toast")),
    errors: window.__errors || [], wide: document.documentElement.scrollWidth > document.documentElement.clientWidth, cut: [...document.querySelectorAll(".due-row:focus-within > .row-actions, .cw-acts")].some((one) => { const box = one.getBoundingClientRect(); return box.right > innerWidth || box.left < 0; }), size: [innerWidth, innerHeight] };
})())"""


def term_is(window, bridge, stage):
    hand_over(stage)
    bridge._connections.check()
    rw.js(window, "window.pywebview.api.connections().then((listing) => window.noir.connections.heard(listing))")
    rw.time.sleep(1.0)


def play(window, bridge):
    rw.wait_for(window, "window.noir && window.noir.app && window.noir.connections.told() ? 'yes' : ''")
    rw.js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message)))")
    rw.js(window, "window.noir.starter.skipAll()")
    rw.js(window, "for (const one of window.noir.courses.missing()) window.noir.courses.make(one, '')")
    rw.go(window, "home")
    row = lambda name: "[...document.querySelectorAll('#content .due-row')].find((one) => one.querySelector('.due-title').innerText.startsWith(%s))" % rw.q(name)  # noqa: E731
    rw.js(window, f"[...{row('Problem set 9')}.querySelectorAll('button')].pop().focus()")
    going = rw.seen(window, "autumn going")
    rw.picture(window, "1-ignore-on-a-row")
    rw.check("While autumn goes on, what was missed is overdue on Home, with Ignore on its row", {"Lab report 3", "Problem set 9"} <= set(going["rows"]) and "2 overdue" in going["say"], [going["say"], going["rows"]])
    rw.js(window, f"[...{row('Problem set 9')}.querySelectorAll('button')].find((one) => one.innerText.trim() === 'Ignore').click()")
    rw.time.sleep(0.6)
    away = rw.seen(window, "one ignored")
    rw.picture(window, "2-ignored")
    rw.check("One press takes it off Home and out of the counts, and says where it went", "Problem set 9" not in away["rows"] and "1 overdue" in away["say"] and "Problem set 9" not in away["week"] and away["toast"] == "Noir ignores Problem set 9. It stays on the Assignments page, under Ignored.", [away["say"], away["toast"]])
    rw.go(window, "coursework")
    rw.js(window, "[...document.querySelectorAll('.cw-group')].find((one) => one.textContent.startsWith('Ignored')).click()")
    rw.time.sleep(0.4)
    rw.js(window, "[...document.querySelectorAll('.cw-row')].find((one) => one.innerText.startsWith('Problem set 9')).click()")
    rw.time.sleep(0.8)
    under = rw.seen(window, "under Ignored")
    rw.picture(window, "3-under-ignored")
    rw.check("It stands under Ignored in its course, and its own page says so", any(one.startswith("Ignored") for one in under["groups"]) and under["title"] == "Problem set 9" and "Ignored" in under["acts"] and "Start on it" not in under["acts"], [under["groups"], under["acts"]])
    rw.press(window, "Ignored", ".cw-acts")
    back = rw.seen(window, "taken back")
    rw.check("One press takes it back", "Ignore" in back["acts"] and not any(one.startswith("Ignored") for one in back["groups"]), back["groups"])
    rw.press(window, "Ignore", ".cw-acts")

    # The school closes the quarter.
    term_is(window, bridge, "over")
    rw.go(window, "home")
    rest = rw.seen(window, "a break")
    rw.picture(window, "4-a-break")
    rw.check("In the break Home lists no assignment, says autumn is over and when winter's courses show", rest["rows"] == [] and rest["badge"] == "" and rest["say"] == "Nothing needs you. Autumn 2026 is over." and rest["week"].startswith("Winter 2027 begins on "), [rest["say"], rest["week"], rest["rows"]])
    rw.check("What is due before long all the same is a number with a way there", "1 thing is still due in the next 7 days" in rest["empty"], rest["empty"])
    rw.go(window, "coursework")
    ahead = rw.seen(window, "a break, the assignments")
    rw.picture(window, "5-a-break-assignments")
    rw.check("The Assignments page has only what winter has posted, under winter's name", [one[0] for one in ahead["courses"]] == ["ELEC 110", "PHIL 101"] and ahead["heads"] == ["Winter 2027coming up"] and ahead["term"] == "Winter 2027", ahead["courses"])
    rw.go(window, "home")
    rw.press(window, "See your Autumn 2026 grades")
    old = rw.seen(window, "looking back")
    rw.picture(window, "6-looking-back")
    rw.check("Autumn is one press away, with each course's grade", old["term"] == "Autumn 2026" and [(one[0], one[2].split()[0]) for one in old["courses"]] == [("BIO 201", "91.4%"), ("ENGL 110", "93.0%"), ("MATH 240", "89.9%")], old["courses"])

    # Winter begins.
    term_is(window, bridge, "winter")
    rw.go(window, "home")
    new = rw.seen(window, "winter")
    rw.picture(window, "7-winter")
    rw.check("Once winter begins only winter's work is listed", set(new["rows"]) <= {"Syllabus questions", "Homework 1", "Reading response 1"} and "Syllabus questions" in new["rows"] and new["say"].endswith("This week: 1 to hand in."), [new["say"], new["rows"]])
    window.resize(900, 700)
    rw.time.sleep(1.0)
    rw.js(window, "[...document.querySelectorAll('#content .due-row button')].pop().focus()")
    small = rw.seen(window, "smaller")
    rw.picture(window, "8-smaller")
    rw.check("Nothing runs off the side at a smaller size, and no error on the page", not small["wide"] and not any(one.get("wide") or one.get("errors") or one.get("cut") for one in rw.report["seen"].values()) and rw.links == [], small["size"])


rw.SEEN, rw.hand_over, rw.play = SEEN, hand_over, play
if __name__ == "__main__":
    sys.exit(rw.main())
