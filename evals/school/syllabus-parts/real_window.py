"""What each thing is called, by its course's own syllabus, and a syllabus that is a PDF, in the real window (26 December 2026).

A made-up student with three made-up courses. CHEM 238's syllabus is a PDF its Syllabus page links to. THEA 130 has its syllabus typed on
that page, and keeps three warm-ups the syllabus doesn't list. GEOG 312 lists no parts anywhere. Home and the Assignments page are looked
at, the PDF is opened on its course's page, and the student says what a warm-up is, and then what the others kept with it are.

Real here: the window, the page, the bridge and the connections. Made up: the student, the courses and the school (handed over as the
browser's helper hands one over). No model and no plan is asked anything. The data folder is a temporary one, the password store is
memory, and nothing is opened in a browser. The window, its pictures (PrintWindow, never a piece of the screen) and the pressing are
evals/school/ai-rules/real_window.py's.

    python evals/school/syllabus-parts/real_window.py [--look]      # writes real_window.json and the pictures here, only if every check holds
"""
import base64
import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rules_window", HERE.parent / "ai-rules" / "real_window.py")
rw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rw)
rw.HERE = HERE
THEATRE = ("<h3>THEA 130: Acting</h3><p>We meet on Tuesday and Thursday afternoons in the black box. Wear something you can move in, and bring the play we are on.</p><h4>Your grade</h4>"
           "<ul><li>Rehearsal journals: 25%</li><li>Scene studies: 30%</li><li>Stagecraft checks: 10%</li><li>Showcase: 35%</li></ul>")
GEOGRAPHY = "<p>We walk the river in week 2, so bring boots. Everything else is on the sheet you were handed on the first day.</p>"


def hand_over():
    made, got = rw.canvas_whole.practice(datetime.now(timezone.utc))
    site, term = made["site"], {key: made["courses"][0][key] for key in ("term", "term_start", "term_end")}
    day = lambda days, hour=16: (datetime.now(timezone.utc) + timedelta(days=days)).replace(hour=hour, minute=0, second=0).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731

    def work(ident, course, name, when, score=None, quiz=False):
        mine = {"workflow_state": "graded", "score": score, "graded_at": day(-9), "submitted_at": day(when)} if score is not None else {"workflow_state": "unsubmitted"}
        return {"id": str(ident), "name": name, "description": "", "due_at": day(when), "points_possible": 10, "submission_types": ["online_quiz"] if quiz else ["online_upload"], "quiz": quiz,
                "allowed_attempts": -1, "locked_for_user": False, "html_url": f"{site}/courses/{course}/assignments/{ident}", "submission": mine}

    courses = [
        ("5", "Organic Chemistry", "CHEM 238", f'<p><a class="instructure_file_link" href="{site}/courses/5/files/81/download">Syllabus</a></p>', True,
         {"Assignments": (40, [work(51, 5, "Chains and rings", 2), work(52, 5, "Naming things", -12, 9), work(53, 5, "Mirror images", -19, 8)]), "Labs": (15, [work(54, 5, "Notebook, weeks 1 to 3", 6)]),
          "Midterms": (25, [work(55, 5, "Midterm 1", -10, 7), work(56, 5, "Midterm 2", 9)]), "Final": (20, [])}),
        ("6", "Acting", "THEA 130", THEATRE, False,
         {"Rehearsal journals": (0, [work(61, 6, "Week 9, in your own words", 1), work(62, 6, "Week 8, in your own words", -8, 10)]), "Scene studies": (0, [work(63, 6, "Two chairs, one letter", 4)]),
          "Stagecraft checks": (0, [work(64, 6, "Light board", 3, quiz=True), work(65, 6, "Rope and weight", -11, 9, quiz=True)]), "Warm-ups": (0, [work(66, 6, "Tongue twisters", 5), work(67, 6, "Breathing", -9, 10), work(68, 6, "Mirrors", -13, 10)])}),
        ("7", "Rivers", "GEOG 312", GEOGRAPHY, False, {"Assignments": (0, [work(71, 7, "River walk test", 5)])}),
    ]
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    host = rw.Host(rw.DATA / "school", lambda message: None, clock=lambda: stamp)
    host.hear({"type": "hello", "version": rw.SHIPPED, "sites": [{"site": site, "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
    for ident, name, code, syllabus, weighted, groups in courses:
        host.hear({"type": "course", "site": site, "course": {"id": ident, "name": name, "code": code, **term, "weighted": weighted, "syllabus": syllabus, "modules": [], "enrollments": [],
                                                             "groups": [{"id": f"{ident}{at}", "name": part, "weight": weight, "assignments": rows} for at, (part, (weight, rows)) in enumerate(groups.items(), 1)]}})
    host.hear({"type": "read", "site": site, "kind": "canvas", "listed": [one[0] for one in courses]})
    raw = Path(got["5/81"]["path"]).read_bytes()
    host.hear({"type": "file", "site": site, "course": "5", "file": "81", "name": "CHEM 238 syllabus.pdf", "mime": "application/pdf", "size": len(raw), "part": 0, "parts": 1, "data": base64.b64encode(raw).decode("ascii")})


SEEN = """JSON.stringify((() => {
  const text = (node) => (node ? node.innerText.trim().replace(/\\s+/g, " ") : "");
  const all = (pick) => [...document.querySelectorAll(pick)].map(text);
  return { say: text(document.querySelector("#content .h-say")), week: text(document.querySelector("#content .h-week")),
    rows: [...document.querySelectorAll("#content .due-row")].map((one) => [text(one.querySelector(".due-title > span")), text(one.querySelector(".due-tag.sort"))]),
    list: [...document.querySelectorAll(".cw-course-body > *, .cw-course-head")].map((one) => (one.matches(".cw-course-head") ? ["=", text(one.querySelector(".cw-course"))] : one.matches(".cw-group") ? ["-", text(one)] : [text(one.querySelector(".cw-title")), text(one.querySelector(".due-tag.sort"))])),
    title: text(document.querySelector(".cw-detail h2")), placed: text(document.querySelector(".cw-placed")), counted: text(document.querySelector(".cw-counted")), sort: text(document.querySelector(".cw-sort")), tabs: all(".cw-tabs button"),
    menu: all(".menu button"), heads: all(".cw-course-page .cw-head"), parts: all(".cw-gpart-head"), files: all(".cw-syllabus .cw-file"), pages: [...document.querySelectorAll(".cw-syllabus .site-paper img")].map((one) => [one.naturalWidth > 0, Math.round(one.getBoundingClientRect().width)]),
    dialog: text(document.querySelector("#layer .dialog")), errors: window.__errors || [],
    wide: document.documentElement.scrollWidth > document.documentElement.clientWidth || [...document.querySelectorAll(".cw-top, .cw-placed, .cw-course-body, .cw-syllabus")].some((one) => one.scrollWidth > one.clientWidth + 1), size: [innerWidth, innerHeight] };
})())"""


def tap(window, pick, nth=0):
    rw.js(window, f"document.querySelectorAll({rw.q(pick)})[{nth}].click()")
    rw.time.sleep(0.6)


def choose(window, word, where=".menu button"):
    rw.js(window, f"[...document.querySelectorAll({rw.q(where)})].find((one) => one.innerText.trim().replace(/\\s+/g, ' ').startsWith({rw.q(word)})).click()")
    rw.time.sleep(0.9)


def play(window, bridge):
    rw.wait_for(window, "window.noir && window.noir.app && window.noir.connections.told() ? 'yes' : ''")
    rw.js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message)))")
    rw.js(window, "window.noir.starter.skipAll(); for (const one of window.noir.courses.missing()) window.noir.courses.make(one, '')")
    rw.go(window, "home")
    home = rw.seen(window, "home")
    rw.picture(window, "1-home")
    tags = dict(home["rows"])
    rw.check("Home calls each thing by its part of the grade, in the syllabus's own words, and nothing by a guess", tags.get("Chains and rings") == "Problem sets" and tags.get("Notebook, weeks 1 to 3") == "Lab notebooks"
             and tags.get("Light board") == "Stagecraft checks" and tags.get("Week 9, in your own words") == "Rehearsal journals" and tags.get("Tongue twisters") == "" and tags.get("River walk test") == "", home["rows"])
    rw.go(window, "coursework")
    rw.time.sleep(0.5)
    rw.js(window, "[...document.querySelectorAll('.cw-course-fold[aria-expanded=false]')].forEach((one) => one.click())")
    rw.time.sleep(0.5)
    listed = rw.seen(window, "the list")
    rw.picture(window, "2-the-list")
    rw.check("What is done stands under the part it is, in the syllabus's own order, and what it doesn't list stands apart", [name.upper() for kind, name in listed["list"] if kind == "-" and "TO DO" not in name.upper()] ==
             ["PROBLEM SETS 2 40%", "MIDTERMS 1 25%", "REHEARSAL JOURNALS 1 25%", "STAGECRAFT CHECKS 1 10%", "NOT ON THE SYLLABUS 2"], listed["list"])
    rw.js(window, "window.noir.coursework.about({ source: 'canvas', course: 'CHEM 238' })")
    rw.wait_for(window, "document.querySelector('.cw-syllabus .site-paper img') ? 'yes' : ''", 20)
    rw.time.sleep(0.6)
    course = rw.seen(window, "the course")
    rw.picture(window, "3-the-course")
    rw.js(window, "document.querySelector('.cw-syllabus').scrollIntoView()")
    rw.picture(window, "4-its-syllabus", 0.1)
    rw.check("A syllabus that is a PDF is on the course's page as it looks, and its parts are the grade's", course["pages"] and course["pages"][0][0] and len(course["pages"]) == 1 and len(course["parts"]) == 4 and "2 pages" in course["files"][0], [course["files"], course["parts"], course["pages"]])
    choose(window, "Show all 2 pages", ".cw-syllabus button")
    rw.time.sleep(1.0)
    rw.check("The rest of it is a press away", len(rw.seen(window, "all of it")["pages"]) == 2)
    rw.open_thing(window, "Tongue twisters")
    one = rw.seen(window, "not listed")
    rw.picture(window, "5-not-on-the-syllabus")
    rw.check("A thing the syllabus doesn't list has no label, and says that is the student's to give", one["sort"] == "Choose its part" and one["placed"].startswith("The syllabus doesn't list this one."), one["placed"])
    tap(window, ".cw-sort")
    menu = rw.seen(window, "the menu")
    rw.picture(window, "6-the-parts")
    rw.check("What it may be is the course's own list", menu["menu"][:5] == ["Rehearsal journals 25%", "Scene studies 30%", "Stagecraft checks 10%", "Showcase 35%", "Not part of the grade"], menu["menu"])
    choose(window, "Rehearsal journals")
    asked = rw.seen(window, "the others")
    rw.picture(window, "7-the-others-too", 0.03)
    rw.check("It is asked once about the rest that are kept with it", "2 more things" in asked["dialog"], asked["dialog"])
    choose(window, "Put them all", "#layer .dialog button")
    after = rw.seen(window, "placed")
    rw.check("Then all three are where the student put them", after["sort"] == "Rehearsal journals" and after["placed"] == "You put this under Rehearsal journals, 25% of the grade." and not any("NOT ON THE SYLLABUS" in name.upper() for _, name in after["list"]), [after["placed"], after["list"]])
    rw.open_thing(window, "River walk test")
    none = rw.seen(window, "no list")
    rw.picture(window, "8-no-list-found")
    rw.check("Where a course lists no parts, that is said and nothing is guessed", none["sort"] == "Choose what it is" and none["placed"].startswith("Noir found no list"), none["placed"])
    window.resize(1000, 700)
    rw.time.sleep(1.0)
    small = rw.seen(window, "smaller")
    rw.picture(window, "9-smaller")
    rw.check("Nothing runs off the side at a smaller size, and no error on the page", not small["wide"] and not small["errors"] and not any(one.get("wide") or one.get("errors") for one in rw.report["seen"].values()), small["size"])


rw.SEEN, rw.hand_over, rw.play = SEEN, hand_over, play
if __name__ == "__main__":
    sys.exit(rw.main())
