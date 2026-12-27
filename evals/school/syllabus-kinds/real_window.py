"""Homework told from exams by the syllabus, in the real window (26 December 2026).

A made-up student with a made-up physics course: tutorial pretests, reading quizzes and a problem set answered in the course site's quiz
tool, quizzes given in section, a midterm. Home and the Assignments page are looked at, then the pretest and the section quiz are opened,
each with the line of the syllabus that says what it is; and the student says one is an exam after all, and takes it back.

Real here: the window, the page, the bridge and the connections. Made up: the student, the course and the school (handed over as the
browser's helper hands one over). No model and no plan is asked anything. The data folder is a temporary one, the password store is
memory, and nothing is opened in a browser. The window, its pictures (PrintWindow, never a piece of the screen) and the pressing are
evals/school/ai-rules/real_window.py's.

    python evals/school/syllabus-kinds/real_window.py [--look]      # writes real_window.json and the pictures here, only if every check holds
"""
import importlib.util
import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rules_window", HERE.parent / "ai-rules" / "real_window.py")
rw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rw)
rw.HERE = HERE
SYLLABUS = ("<h3>PHYS 151: Mechanics</h3><p>Lectures meet on Monday, Wednesday and Friday. Office hours are after class on Tuesdays.</p><h4>Grading</h4><ul><li>Exams: 55%</li><li>Quizzes: 10%</li><li>Tutorials: 10%</li><li>Labs: 15%</li><li>Homework: 10%</li></ul>"
            "<h4>Tutorials</h4><p>Each tutorial begins with a short talk. Pretests are graded on completion, not correctness, and close at 8 am on the day of your tutorial.</p>"
            "<h4>Quizzes</h4><p>Section quizzes are given at the start of section, closed book. Reading quizzes are due before each lecture.</p><h4>Exams</h4><p>Two midterms and a final. All are closed book.</p>")


def hand_over():
    made, _ = rw.canvas_whole.practice(datetime.now(timezone.utc))
    site, term = made["site"], {key: made["courses"][0][key] for key in ("term", "term_start", "term_end")}
    day = lambda days, hour=16: (datetime.now(timezone.utc) + timedelta(days=days)).replace(hour=hour, minute=0, second=0).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    work = lambda ident, name, when, quiz=False: {"id": str(ident), "name": name, "description": "", "due_at": day(when), "points_possible": 10, "submission_types": ["online_quiz"] if quiz else ["online_upload"], "quiz": quiz,  # noqa: E731
                                                  "allowed_attempts": -1, "locked_for_user": False, "html_url": f"{site}/courses/1/assignments/{ident}", "submission": {"workflow_state": "unsubmitted"}}
    groups = {"Imported Assignments": [work(1, "Tut 12 Pretest", 2, True), work(2, "Tut 13 Pretest", 6, True), work(6, "Problem set 4", 3, True)], "Quizzes": [work(3, "Section quiz 2", 4, True), work(4, "Reading quiz 8", 1, True)],
              "Exams": [work(5, "Midterm 2", 5)], "Labs": [work(7, "Lab report 3", 6)]}
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    host = rw.Host(rw.DATA / "school", lambda message: None, clock=lambda: stamp)
    host.hear({"type": "hello", "version": rw.SHIPPED, "sites": [{"site": site, "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
    host.hear({"type": "course", "site": site, "course": {"id": "1", "name": "Mechanics", "code": "PHYS 151", **term, "weighted": False, "syllabus": SYLLABUS, "modules": [], "enrollments": [],
                                                         "groups": [{"id": str(at), "name": name, "weight": 0, "assignments": rows} for at, (name, rows) in enumerate(groups.items(), 1)]}})
    host.hear({"type": "read", "site": site, "kind": "canvas", "listed": ["1"]})


SEEN = """JSON.stringify((() => {
  const text = (node) => (node ? node.innerText.trim().replace(/\\s+/g, " ") : "");
  const all = (pick) => [...document.querySelectorAll(pick)].map(text);
  return { say: text(document.querySelector("#content .h-say")), week: text(document.querySelector("#content .h-week")), rows: [...document.querySelectorAll("#content .due-row")].map((one) => [text(one.querySelector(".due-title")).replace(/ EXAM$/, ""), text(one.querySelector(".due-tag.sort"))]),
    list: [...document.querySelectorAll(".cw-row")].map((one) => [text(one.querySelector(".cw-title")), text(one.querySelector(".due-tag.sort"))]), title: text(document.querySelector(".cw-detail h2")), counted: text(document.querySelector(".cw-counted")), quote: text(document.querySelector(".cw-counted q")),
    sort: text(document.querySelector(".cw-sort")), hint: (document.querySelector(".cw-sort") || {}).title || "", tabs: all(".cw-tabs button"), errors: window.__errors || [],
    wide: document.documentElement.scrollWidth > document.documentElement.clientWidth || [...document.querySelectorAll(".cw-top, .cw-counted")].some((one) => one.scrollWidth > one.clientWidth + 1), size: [innerWidth, innerHeight] };
})())"""
rw.SEEN = SEEN


def play(window, bridge):
    rw.wait_for(window, "window.noir && window.noir.app && window.noir.connections.told() ? 'yes' : ''")
    rw.js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message)))")
    rw.js(window, "window.noir.starter.skipAll(); for (const one of window.noir.courses.missing()) window.noir.courses.make(one, '')")
    rw.go(window, "home")
    home = rw.seen(window, "home")
    tags = dict(home["rows"])
    rw.check("Home counts the pretests as work to hand in, and only the midterm and the section quiz as exams", "5 to hand in" in home["say"] + home["week"] and "2 exams" in home["say"] + home["week"] and tags.get("Tut 12 Pretest") == "" and tags.get("Section quiz 2") == "EXAM", [home["say"], home["week"], home["rows"]])
    rw.picture(window, "1-home")
    rw.go(window, "coursework")
    rw.press(window, "EXAMS")  # as it is drawn
    exams = rw.seen(window, "exams")
    rw.check("Exams lists the midterm and the section quiz, and no pretest", {one[0] for one in exams["list"]} == {"Midterm 2", "Section quiz 2"}, exams["list"])
    rw.picture(window, "2-exams")
    rw.press(window, "ALL")
    for title, name, says, sort in (("Tut 12 Pretest", "3-a-pretest", "Counted as homework, not an exam. Its syllabus says:", "To hand in"), ("Section quiz 2", "4-a-quiz-in-section", "Counted as an exam. Its syllabus says:", "Exam")):
        rw.open_thing(window, title)
        one = rw.seen(window, title)
        rw.check(f"{title}: says what it is counted as, with the syllabus's own words, and offers no draft", one["title"] == title and one["counted"].startswith(says) and one["quote"] in SYLLABUS and len(one["quote"]) > 20 and one["sort"] == sort and len(one["tabs"]) == 1, one)
        rw.picture(window, name)
    rw.open_thing(window, "Tut 12 Pretest")
    rw.js(window, "document.querySelector('.cw-sort').click()")
    rw.time.sleep(0.4)
    rw.js(window, "[...document.querySelectorAll('#layer button, .menu button')].find((b) => b.innerText.trim() === 'Exam').click()")
    rw.time.sleep(0.8)
    said = rw.seen(window, "said to be an exam")
    rw.js(window, "document.querySelector('.cw-sort').click()")
    rw.time.sleep(0.4)
    rw.js(window, "[...document.querySelectorAll('#layer button, .menu button')].find((b) => b.innerText.trim() === 'Let Noir tell again').click()")
    rw.time.sleep(0.8)
    back = rw.seen(window, "told again")
    rw.check("The student's own word comes first, and can be taken back", said["sort"] == "Exam" and said["counted"] == "" and back["sort"] == "To hand in" and back["counted"].startswith("Counted as homework"), [said["sort"], said["counted"], back["sort"], back["counted"]])
    rw.open_thing(window, "Lab report 3")
    lab = rw.seen(window, "Lab report 3")
    rw.check("A lab report still has its draft, and nothing is said of what its name settled", len(lab["tabs"]) == 2 and lab["counted"] == "", lab["tabs"])
    rw.open_thing(window, "Tut 12 Pretest")
    window.resize(1000, 700)
    rw.time.sleep(1.0)
    small = rw.seen(window, "smaller")
    rw.picture(window, "5-smaller")
    rw.check("Nothing runs off the side at a smaller size, and no error on the page", not small["wide"] and not small["errors"] and not any(one.get("wide") or one.get("errors") for one in rw.report["seen"].values()), small["size"])


rw.hand_over, rw.play = hand_over, play
if __name__ == "__main__":
    code = rw.main()
    sys.exit(code)
