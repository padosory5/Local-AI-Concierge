"""A course hidden and shown again, in the real window (27 December 2026).

The user's course site lists an advising page as one of their courses, with a grade: nothing it says tells such a thing from a class, so it is
theirs to hide. A made-up student with this quarter's two courses and a noticeboard with a thing due, and an old quarter with a noticeboard of
its own. Real here: the window, the page, the bridge and the connections. Made up: the student, the courses and the school, as
evals/school/past-quarter/real_window.py hands them over. No model and no plan is asked anything.

    python evals/school/hide-a-course/real_window.py [--look]      # writes real_window.json and the pictures here, only if every check holds
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("past_quarter", HERE.parent / "past-quarter" / "real_window.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
rw = old.rw
rw.HERE = HERE
SITE, BOARD, ALUMNI = old.SITE, "Geography Noticeboard", old.OLD[3][1]


class WithBoard(rw.Host):
    """The made-up school handed over as before, with the noticeboard among this quarter's courses."""

    def hear(self, told):
        if told["type"] == "read":
            work = [{"id": str(31 + at), "name": name, "description": "<p>When you can.</p>", "due_at": rw.day(when), "points_possible": 1, "submission_types": ["online_upload"], "html_url": f"{SITE}/courses/3/assignments/{31 + at}",
                     "submission": {"workflow_state": "unsubmitted"}} for at, (name, when) in enumerate([("Meet your adviser", 2), ("Fill in the careers survey", 4)])]
            super().hear({"type": "course", "site": SITE, "course": {"id": "3", "name": BOARD, "code": BOARD, "term": "Winter 2027", "term_start": rw.day(-6), "term_end": rw.day(70), "weighted": False, "syllabus": "", "modules": [],
                                                                     "enrollments": [{"type": "student", "computed_current_score": 71.0}], "groups": [{"id": "39", "name": "Reminders", "weight": 0, "assignments": work}]}})
            told = {**told, "listed": [*told["listed"], "3"]}
        return super().hear(told)


rw.Host = WithBoard
SEEN = old.SEEN.replace("title: text(document.querySelector(\".cw-detail h2\")),", """title: text(document.querySelector(".cw-detail h2")), hidden: all(".cw-hidden"), away: all(".cw-away"), toast: text(document.querySelector("#toast")), dialog: text(document.querySelector("#layer .dialog")),
    home: { say: text(document.querySelector("#content .h-say")), week: text(document.querySelector("#content .h-week")), rows: all("#content .due-title > span:first-child"), stands: all("#content .stand-course") },""")


def about(window, name):
    rw.js(window, "[...document.querySelectorAll('.cw-course-head')].find((one) => one.innerText.includes(%s)).querySelector('.cw-about').click()" % rw.q(name))
    rw.time.sleep(1.2)


def play(window, bridge):
    rw.wait_for(window, "window.noir && window.noir.app && window.noir.connections.told() ? 'yes' : ''")
    rw.js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message)))")
    rw.js(window, "window.noir.starter.skipAll()")
    rw.go(window, "home")
    before = rw.seen(window, "home before")["home"]
    rw.check("The noticeboard stands on Home among the courses", "Meet your adviser" in before["rows"] and BOARD in before["stands"], [before["rows"], before["stands"]])
    rw.go(window, "coursework")
    about(window, BOARD)
    page = rw.seen(window, "its own page")
    rw.picture(window, "1-its-own-page")
    rw.check("Its own page has the one press", page["title"] == BOARD and "Hide this course" in page["acts"], page["acts"])
    rw.js(window, "[...document.querySelectorAll('.cw-acts button')].find((one) => one.innerText.trim() === 'Hide this course').click()")
    rw.time.sleep(0.6)
    ask = rw.seen(window, "the question")
    rw.picture(window, "2-the-question", 0.05)  # the dialog dims all of the page
    rw.check("With work still to do in it, that is said first", ask["dialog"].startswith(f"Hide {BOARD}?") and "2 things to do in it leave Home too" in ask["dialog"] and any(one[0] == BOARD for one in ask["courses"]), ask["dialog"])
    rw.js(window, "[...document.querySelectorAll('#layer .dialog button')].find((one) => one.innerText.trim() === 'Hide it').click()")
    rw.time.sleep(1.0)
    done = rw.seen(window, "hidden")
    rw.picture(window, "3-hidden")
    rw.check("It is off the list, with one line at the end that holds it", [one[0] for one in done["courses"]] == ["ELEC 110", "PHIL 101"] and len(done["hidden"]) == 1 and done["hidden"][0].startswith("HIDDEN") and done["away"] == [], [done["courses"], done["hidden"]])
    rw.check("And it says where it went", done["toast"] == f"{BOARD} is hidden. It's at the end of the list, under Hidden.", done["toast"])
    rw.go(window, "home")
    home = rw.seen(window, "home after")["home"]
    rw.picture(window, "4-home")
    rw.check("Home has nothing of it, and all of the rest", not {"Meet your adviser", "Fill in the careers survey"} & set(home["rows"]) and BOARD not in home["stands"] and set(home["rows"]) == set(before["rows"]) - {"Meet your adviser", "Fill in the careers survey"}, home)
    rw.go(window, "coursework")
    rw.js(window, "document.querySelector('.cw-hidden').click()")
    rw.time.sleep(0.5)
    opened = rw.seen(window, "the hidden ones")
    rw.picture(window, "5-the-hidden-ones")
    rw.check("Opened, it is there with its way back, inside the column", opened["away"] == [f"{BOARD} Show again"] and opened["over"] == [], [opened["away"], opened["over"]])
    rw.js(window, "document.querySelector('.cw-away button').click()")
    rw.time.sleep(0.8)
    back = rw.seen(window, "shown again")
    rw.check("One press shows it again", BOARD in [one[0] for one in back["courses"]] and back["hidden"] == [], back["courses"])
    old.choose(window, "Spring 2024")
    about(window, ALUMNI)
    rw.js(window, "[...document.querySelectorAll('.cw-acts button')].find((one) => one.innerText.trim() === 'Hide this course').click()")
    rw.time.sleep(1.0)
    past = rw.seen(window, "an old quarter")
    rw.picture(window, "6-an-old-quarter")
    rw.check("One of an old quarter goes with one press, and stays under that quarter", past["term"] == "Spring 2024" and [one[0] for one in past["courses"]] == ["BIO 201 C", "THEA 130 G and H", "URBS 205"] and past["dialog"] == "" and len(past["hidden"]) == 1, [past["courses"], past["hidden"]])
    kept = json.loads((rw.DATA / "connections.json").read_text(encoding="utf-8"))["marks"]["away"]
    rw.check("What is kept is its name and its quarter", [(one["course"], one["terms"]) for one in kept] == [(ALUMNI, ["2024-spring"])], kept)
    window.resize(900, 700)
    rw.time.sleep(1.0)
    small = rw.seen(window, "smaller")
    rw.check("Nothing runs over at a smaller size, no error on the page, and nothing opened", small["over"] == [] and not small["wide"] and not any(one.get("errors") for one in rw.report["seen"].values()) and rw.links == [], small["over"])


rw.SEEN, rw.hand_over, rw.play = SEEN, old.hand_over, play
if __name__ == "__main__":
    sys.exit(rw.main())
