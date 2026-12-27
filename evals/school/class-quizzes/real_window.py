"""Quizzes written in lecture, apart from the exams, in the real window (26 December 2026).

A made-up student with two made-up courses. In PHYS 151 there are short quizzes written in lecture that count for a tenth of the grade,
beside a midterm. In MUS 130 two quizzes are all that is sat, for most of the grade. Home and the Assignments page are looked at, a
lecture's quiz and one of the large ones are opened, and the student says one is an exam after all, and takes it back.

Real here: the window, the page, the bridge and the connections. Made up: the student, the courses and the school (handed over as the
browser's helper hands one over). No model and no plan is asked anything. The data folder is a temporary one, the password store is
memory, and nothing is opened in a browser. The window, its pictures (PrintWindow, never a piece of the screen) and the pressing are
evals/school/ai-rules/real_window.py's.

    python evals/school/class-quizzes/real_window.py [--look]      # writes real_window.json and the pictures here, only if every check holds
"""
import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("kinds_window", HERE.parent / "syllabus-kinds" / "real_window.py")
kinds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kinds)
rw = kinds.rw
rw.HERE = HERE
PHYSICS = ("<h3>PHYS 151: Mechanics</h3><p>Lectures meet on Monday, Wednesday and Friday.</p><h4>Grading</h4><ul><li>Reading quizzes: 5%</li><li>Lecture quizzes: 10%</li><li>Midterms: 40%</li><li>Final exam: 25%</li><li>Labs: 20%</li></ul>"
           "<h4>Lecture quizzes</h4><p>Lecture quizzes are written by hand in class most days, mostly for participation.</p><h4>Reading quizzes</h4><p>Reading quizzes are due the evening before each lecture.</p>")
MUSIC = "<h3>MUS 130: Listening</h3><h4>Grading</h4><ul><li>Quizzes: 60%</li><li>Concert reports: 40%</li></ul><p>Quizzes are given in class. There is no final.</p>"


def hand_over():
    made, _ = rw.canvas_whole.practice(datetime.now(timezone.utc))
    site, term = made["site"], {key: made["courses"][0][key] for key in ("term", "term_start", "term_end")}
    day = lambda days, hour=16: (datetime.now(timezone.utc) + timedelta(days=days)).replace(hour=hour, minute=0, second=0).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731

    def work(ident, name, when, course="1", quiz=False, types=("online_upload",)):
        return {"id": str(ident), "name": name, "description": "", "due_at": day(when), "points_possible": 10, "submission_types": ["online_quiz"] if quiz else list(types), "quiz": quiz, "allowed_attempts": -1,
                "locked_for_user": False, "html_url": f"{site}/courses/{course}/assignments/{ident}", "submission": {"workflow_state": "unsubmitted"}}

    physics = {"Lecture quizzes": [work(n, f"Lecture {n + 20}", when, types=("on_paper",)) for n, when in ((1, 1), (2, 2), (3, 3), (4, 4))], "Reading quizzes": [work(5, "Reading quiz 8", 2, quiz=True)],
               "Midterms": [work(6, "Midterm 2", 5, types=("on_paper",))], "Labs": [work(7, "Lab report 3", 6)]}
    music = {"Quizzes": [work(11, "Quiz 2", 6, "2", types=("on_paper",))], "Concert reports": [work(12, "Concert report 2", 4, "2")]}
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    host = rw.Host(rw.DATA / "school", lambda message: None, clock=lambda: stamp)
    host.hear({"type": "hello", "version": rw.SHIPPED, "sites": [{"site": site, "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
    for ident, name, code, syllabus, groups in (("1", "Mechanics", "PHYS 151", PHYSICS, physics), ("2", "Listening", "MUS 130", MUSIC, music)):
        host.hear({"type": "course", "site": site, "course": {"id": ident, "name": name, "code": code, **term, "weighted": False, "syllabus": syllabus, "modules": [], "enrollments": [],
                                                             "groups": [{"id": f"{ident}{at}", "name": part, "weight": 0, "assignments": rows} for at, (part, rows) in enumerate(groups.items(), 1)]}})
    host.hear({"type": "read", "site": site, "kind": "canvas", "listed": ["1", "2"]})


def choose(window, word):
    rw.js(window, "document.querySelector('.cw-sort').click()")
    rw.time.sleep(0.4)
    rw.js(window, f"[...document.querySelectorAll('#layer button, .menu button')].find((b) => b.innerText.trim() === '{word}').click()")
    rw.time.sleep(0.8)


def play(window, bridge):
    rw.wait_for(window, "window.noir && window.noir.app && window.noir.connections.told() ? 'yes' : ''")
    rw.js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message)))")
    rw.js(window, "window.noir.starter.skipAll(); for (const one of window.noir.courses.missing()) window.noir.courses.make(one, '')")
    rw.go(window, "home")
    home = rw.seen(window, "home")
    said, tags = f"{home['say']} {home['week']}", {title.removesuffix(" QUIZ"): tag for title, tag in home["rows"]}  # its word is in the same cell, drawn in capitals
    rw.check("Home counts the lecture quizzes apart from the exams, and names the midterm before any of them", "2 exams" in said and "4 quizzes" in said and said.index("Midterm 2") < said.index("Lecture 21")
             and tags.get("Lecture 21") == "QUIZ" and tags.get("Midterm 2") == "EXAM" and tags.get("Reading quiz 8") == "", [said, home["rows"]])
    rw.picture(window, "1-home")
    rw.go(window, "coursework")
    rw.press(window, "EXAMS")  # as it is drawn
    exams = rw.seen(window, "exams")
    rw.check("Exams lists the midterm and the quizzes that are most of a grade, and none written in lecture", {one[0] for one in exams["list"]} == {"Midterm 2", "Quiz 2"}, exams["list"])
    rw.picture(window, "2-exams")
    rw.press(window, "ALL")
    for title, name, counted, sort in (("Lecture 21", "3-a-lecture-quiz", "Counted as a quiz, not an exam: it is graded under Lecture quizzes, 10% of the grade.", "Quiz"),
                                       ("Quiz 2", "4-quizzes-that-are-the-exams", "Counted as an exam: it is graded under Quizzes, 60% of the grade.", "Exam")):
        rw.open_thing(window, title)
        one = rw.seen(window, title)
        rw.check(f"{title}: says what it is counted as and by which part of the grade, and offers no draft", one["title"] == title and one["counted"] == counted and one["sort"] == sort and one["tabs"] == ["What it covers"], one)
        rw.picture(window, name)
    rw.open_thing(window, "Lecture 21")
    choose(window, "Exam")
    mine = rw.seen(window, "said to be an exam")
    choose(window, "Let Noir tell again")
    back = rw.seen(window, "told again")
    rw.check("The student's own word comes first, and can be taken back", mine["sort"] == "Exam" and mine["counted"] == "" and back["sort"] == "Quiz" and back["counted"].startswith("Counted as a quiz"), [mine["sort"], back["sort"], back["counted"]])
    window.resize(1000, 700)
    rw.time.sleep(1.0)
    small = rw.seen(window, "smaller")
    rw.picture(window, "5-smaller")
    rw.check("Nothing runs off the side at a smaller size, and no error on the page", not small["wide"] and not small["errors"] and not any(one.get("wide") or one.get("errors") for one in rw.report["seen"].values()), small["size"])


rw.hand_over, rw.play = hand_over, play
if __name__ == "__main__":
    sys.exit(rw.main())
