"""A quarter that is over, chosen on the Assignments page, in the real window (27 December 2026).

The user chose an old quarter from the chooser and sent a picture of it: "once I click a different quarter why is it showing it weird".
The list ran over the line beside it and across the page, every row said "Finished" and "final", its courses were called "ARCHIVED: ...",
and the rest of the page said "Nothing to show here."

A made-up student with this quarter's two courses, and one of years ago whose four courses the school has renamed: long names, a grade in
letters and numbers, and one that is no class at all. Real here: the window, the page, the bridge and the connections. Made up: the
student, the courses and the school, handed over as the browser's helper hands one over. No model and no plan is asked anything. The window,
its pictures (PrintWindow, never a piece of the screen) and the pressing are evals/school/ai-rules/real_window.py's.

    python evals/school/past-quarter/real_window.py [--look]      # writes real_window.json and the pictures here, only if every check holds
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
OLD = [("81", "ARCHIVED: BIO 201 C", "ARCHIVED: Cells and Tissues", 88.4, None), ("82", "ARCHIVED: THEA 130 G and H", "ARCHIVED: Stagecraft", 79.6, "3.1"),
       ("83", "ARCHIVED: URBS 205", "ARCHIVED: How Cities Grow", 93.1, None), ("84", "Careers Noticeboard for Geographers and Planners", "Careers Noticeboard for Geographers and Planners", 66.7, None)]


def hand_over():
    now = {"term": "Winter 2027", "term_start": rw.day(-6), "term_end": rw.day(70)}
    old = {"term": "Spring 2024", "term_start": rw.day(-1008), "term_end": rw.day(-930)}

    def work(ident, course, name, when):
        return {"id": str(ident), "name": name, "description": "<p>As in class.</p>", "due_at": rw.day(when), "points_possible": 20, "submission_types": ["online_upload"],
                "html_url": f"{SITE}/courses/{course}/assignments/{ident}", "submission": {"workflow_state": "unsubmitted", **({"missing": True} if when < 0 else {})}}

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    host = rw.Host(rw.DATA / "school", lambda message: None, clock=lambda: stamp)
    host.hear({"type": "hello", "version": rw.SHIPPED, "sites": [{"site": SITE, "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
    going = [("1", "Electronics", "ELEC 110", [work(11, 1, "Syllabus questions", 3), work(12, 1, "Homework 1", -1)]), ("2", "What We Know", "PHIL 101", [work(21, 2, "Reading response 1", 5)])]
    for ident, name, code, rows in going:
        host.hear({"type": "course", "site": SITE, "course": {"id": ident, "name": name, "code": code, **now, "weighted": False, "syllabus": "<p>We meet twice a week.</p>", "modules": [],
                                                              "enrollments": [{"type": "student", "computed_current_score": 91.0, "computed_current_grade": "A-"}], "groups": [{"id": f"{ident}1", "name": "Homework", "weight": 0, "assignments": rows}]}})
    for ident, code, name, score, grade in OLD:
        host.hear({"type": "course", "site": SITE, "course": {"id": ident, "name": name, "code": code, **old, "weighted": False, "skipped": "past", "syllabus": "", "modules": [], "groups": [],
                                                              "enrollments": [{"type": "student", "computed_current_score": score, "computed_final_score": score, "computed_final_grade": grade}]}})
    host.hear({"type": "read", "site": SITE, "kind": "canvas", "listed": [one[0] for one in going] + [one[0] for one in OLD]})


# What runs out of its own box is looked for in the list itself: the page as a whole never got wider, so the plays before this one saw nothing.
SEEN = """JSON.stringify((() => {
  const text = (node) => (node ? node.innerText.trim().replace(/\\s+/g, " ") : "");
  const all = (pick) => [...document.querySelectorAll(pick)].map(text);
  const list = document.querySelector(".cw-list"), box = list ? list.getBoundingClientRect() : null, edge = box ? box.right - parseFloat(getComputedStyle(list).paddingRight) + 1 : 0;
  const lead = document.querySelector(".cw-term"), at = lead ? lead.getBoundingClientRect() : null;
  return { term: text(lead), termAt: at ? [Math.round(at.left - box.left), Math.round(at.top - box.top)] : null, chips: all(".cw-chip"),
    courses: [...document.querySelectorAll(".cw-course-head")].map((one) => [text(one.querySelector(".cw-course")), text(one.querySelector(".cw-grade")), text(one.querySelector(".cw-course-says"))]),
    over: box ? [...list.querySelectorAll("*")].filter((one) => one.getBoundingClientRect().right > edge).map((one) => `${one.getAttribute("class") || one.tagName}: ${one.textContent.slice(0, 40)}`).slice(0, 12) : [],
    cut: box ? [...list.querySelectorAll(".cw-course")].filter((one) => one.scrollWidth > one.clientWidth + 1 || one.scrollHeight > one.clientHeight + 2).map(text) : [],
    beside: [...document.querySelectorAll(".cw-course-row")].map((one) => { const a = one.querySelector(".cw-course").getBoundingClientRect(), b = one.querySelector(".cw-grade"); return Boolean(b) && b.getBoundingClientRect().top < a.bottom; }),
    title: text(document.querySelector(".cw-detail h2")), detail: all(".cw-detail p"), heads: all(".cw-detail .cw-head"), acts: all(".cw-detail button"),
    errors: window.__errors || [], wide: document.documentElement.scrollWidth > document.documentElement.clientWidth, size: [innerWidth, innerHeight] };
})())"""


def choose(window, name):
    rw.js(window, "document.querySelector('.cw-term').click()")
    rw.time.sleep(0.4)
    rw.js(window, "[...document.querySelectorAll('.menu button, .menu-item')].find((one) => one.innerText.includes(%s)).click()" % rw.q(name))
    rw.time.sleep(0.8)


def play(window, bridge):
    rw.wait_for(window, "window.noir && window.noir.app && window.noir.connections.told() ? 'yes' : ''")
    rw.js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message)))")
    rw.js(window, "window.noir.starter.skipAll()")
    rw.go(window, "coursework")
    this = rw.seen(window, "this quarter")
    rw.picture(window, "1-this-quarter")
    rw.check("This quarter's courses keep to their column", this["over"] == [] and this["cut"] == [] and [one[0] for one in this["courses"]] == ["ELEC 110", "PHIL 101"], [this["over"], this["courses"]])
    choose(window, "Spring 2024")
    old = rw.seen(window, "an old quarter")
    rw.picture(window, "2-an-old-quarter")
    rw.check("An old quarter's list keeps to its column, with no name cut", old["over"] == [] and old["cut"] == [], [old["over"], old["cut"]])
    rw.check("Its courses go by their own names, each with its grade, and what is true of all of them is said once", old["courses"] == [["BIO 201 C", "88.4%", "Final grade"], ["Careers Noticeboard for Geographers and Planners", "66.7%", "Final grade"],
             ["THEA 130 G and H", "79.6% 3.1", "Final grade"], ["URBS 205", "93.1%", "Final grade"]], old["courses"])
    rw.check("The chooser stands where it stood, and there is nothing to filter", old["termAt"] == this["termAt"] and old["chips"] == [] and this["chips"] == ["ALL", "TO HAND IN", "EXAMS", "GRADES"], [this["termAt"], old["termAt"], old["chips"]])
    rw.check("The rest of the page says why there is no work here", len(old["detail"]) == 1 and old["detail"][0].startswith("Spring 2024 is over."), old["detail"])
    rw.js(window, "[...document.querySelectorAll('.cw-about')][2].click()")
    rw.time.sleep(1.2)
    about = rw.seen(window, "about an old course")
    rw.picture(window, "3-about-an-old-course")
    rw.check("About an old course is its own name and grade, and says its work isn't read", about["title"] == "Stagecraft" and any("doesn't read its work" in one for one in about["detail"]), [about["title"], about["detail"]])
    choose(window, "Winter 2027")
    back = rw.seen(window, "back again")
    rw.check("Back to this quarter, it is as it was", back["courses"] == this["courses"] and back["chips"] == this["chips"] and back["title"] == this["title"], [back["courses"], back["title"]])
    # What a grade can be said to be, at its longest: the listing as told, with those words put on three of its lines.
    rw.js(window, """(() => { window.__was = window.noir.connections.told(); const told = JSON.parse(JSON.stringify(window.__was)), line = (name) => told.due.standing.find((one) => one.course === name);
      Object.assign(line("ELEC 110"), { estimate: true, by: "syllabus", counted: 4 }); Object.assign(line("PHIL 101"), { leaves_out: 12 }); Object.assign(line("THEA 130 G and H"), { unchecked: 12, outside_from: ["Another place"] });
      window.noir.connections.heard(told); return true; })()""")
    rw.time.sleep(0.8)
    said = rw.seen(window, "longer words, this quarter")
    rw.picture(window, "4-longer-words")
    choose(window, "Spring 2024")
    long = rw.seen(window, "longer words, an old quarter")
    rw.check("What a grade is said to be, however long, keeps to the column and cuts no name", said["over"] == long["over"] == [] and said["cut"] == long["cut"] == [] and "Noir\u2019s estimate".upper() in said["courses"][0][1].upper()
             and "ELSEWHERE" in long["courses"][2][1].upper() and said["beside"][0] and long["courses"][2][2] == "Finished", [said["over"], long["over"], said["courses"], long["courses"][2]])
    rw.js(window, "window.noir.connections.heard(window.__was)")
    rw.time.sleep(0.6)
    for at, (wide, tall) in enumerate([(1100, 760), (900, 700)], 5):
        window.resize(wide, tall)
        rw.time.sleep(1.0)
        small = rw.seen(window, f"{wide} wide")
        rw.picture(window, f"{at}-at-{wide}")
        rw.check(f"At {wide} by {tall} nothing runs over", small["over"] == [] and small["cut"] == [] and not small["wide"], [small["over"], small["cut"]])
    rw.check("No error on the page, and nothing opened", not any(one.get("errors") for one in rw.report["seen"].values()) and rw.links == [], rw.links)


rw.SEEN, rw.hand_over, rw.play = SEEN, hand_over, play
if __name__ == "__main__":
    sys.exit(rw.main())
