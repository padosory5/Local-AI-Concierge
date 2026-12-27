"""Courses' own websites, in the real window (26 December 2026).

A made-up student with four made-up courses. MATH 240 keeps its schedule and syllabus on a website of its own; CIVE 310's assignment only says to see the course site,
where the sheet is a PDF; URBS 205 uses a publisher's homework and a discussion board, which Noir leaves alone. The student is told on Home, says yes on the sheet, looks at the
dates once, reads the questions, and a day later sees what is new and what moved.

Real here: the window, the page, the bridge, the connections and what reads a site. Made up: the student, the courses, the school (handed over as the browser's helper hands
one over) and the internet, which is a table in this file: no website is asked anything. No model and no plan is asked either. The data folder is a temporary one and
nothing is opened in a browser. The window, its pictures (PrintWindow, never a piece of the screen) and the pressing are evals/school/ai-rules/real_window.py's.

    python evals/school/course-sites/real_window.py [--look]      # writes real_window.json and the pictures here, only if every check holds
"""
import functools
import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rules_window", HERE.parent / "ai-rules" / "real_window.py")
rw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rw)
rw.HERE = HERE
sys.path.insert(0, str(HERE.parents[2]))
from tests.test_papers import pdf  # noqa: E402

MATH, HYDRO = "math240.college.example", "hydro.college.example"
SKEW = timedelta(0)  # a day later, in the play's second half
ASKED: list[str] = []


def now():
    return datetime.now(timezone.utc) + SKEW


def day(ahead, form="{0:%a %b} {1}"):
    on = datetime.now().astimezone().date() + timedelta(days=ahead)
    return form.format(on, on.day)


def pages():
    schedule = (f"<title>Schedule</title><h1>Schedule</h1><ul><li>Worksheet 2 due {day(4)}</li><li><a href='ps3.html'>Problem set 3</a> due {day(6)}</li><li>Problem set 4 due {day(13)}</li><li>Midterm 1, in class, {day(16 if not SKEW else 18)}</li>"
                + (f"<li>Problem set 5 due {day(20)}</li>" if SKEW else "") + "</ul>")
    return {
        f"https://{MATH}/": "<title>MATH 240</title><h1>MATH 240: Calculus II</h1><p><a href='schedule.html'>Schedule</a> <a href='syllabus.html'>Syllabus</a></p>", f"https://{MATH}/schedule.html": schedule,
        f"https://{MATH}/syllabus.html": "<title>Syllabus</title><h1>Syllabus</h1><h2>Your grade</h2><ul><li>Weekly problems: 30%</li><li>Midterms: 40%</li><li>Final: 30%</li></ul><h2>AI tools</h2><p>You may use AI tools to study. You may not use AI to write anything you hand in.</p>",
        f"https://{MATH}/ps3.html": "<title>Problem set 3</title><h1>Problem set 3</h1><p>Show your working.</p><ol><li>Find the sum of the first ten terms of 1 + 1/2 + 1/4 + ...</li><li>Explain why that series has a finite sum.</li></ol>",
        f"https://{HYDRO}/cive310/ps2.pdf": pdf([(72, 80, "CIVE 310  Problem set 2", (0, 0, 0), 16), (72, 140, "1. A town uses 9,000 cubic metres of water on its busiest day. Size the storage it needs."), (72, 158, "Show each step, and say what you assumed."),
                                                 (72, 230, "2. Water runs through 400 m of pipe, 300 mm across. Find the head lost when 0.12 cubic"), (72, 248, "metres pass each second."), (72, 320, "3. Repeat question 2 with the pipe ten years older. What should the town do?")]),
    }


class Reply:
    def __init__(self, status, body):
        self.status_code, self.content = status, body if isinstance(body, bytes) else body.encode("utf-8")
        self.headers = {"Content-Type": "application/pdf" if isinstance(body, bytes) else "text/html; charset=utf-8"}


def internet(url, headers=None, params=None):
    ASKED.append(url)
    told = pages().get(url)
    return Reply(200, told) if told is not None else Reply(404, "")


def hand_over():
    made, _ = rw.canvas_whole.practice(datetime.now(timezone.utc))
    site, term = made["site"], {key: made["courses"][0][key] for key in ("term", "term_start", "term_end")}
    term = {**term, "term_start": (datetime.now(timezone.utc) - timedelta(days=20)).strftime("%Y-%m-%dT08:00:00Z")}

    def work(ident, course, name, ahead, asks=""):
        due = (datetime.now().astimezone() + timedelta(days=ahead)).replace(hour=23, minute=59, second=0).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"id": str(ident), "name": name, "description": asks, "due_at": due, "points_possible": 25, "submission_types": ["online_upload"], "quiz": False, "allowed_attempts": -1, "locked_for_user": False,
                "html_url": f"{site}/courses/{course}/assignments/{ident}", "submission": {"workflow_state": "unsubmitted"}}

    outside = lambda *links: [{"name": "Week 1", "items": [{"title": name, "type": "ExternalUrl", "external_url": link} for name, link in links]}]  # noqa: E731
    courses = [
        ("2", "Calculus II", "MATH 240", f'<p>Everything for this course is on the <a href="https://{MATH}/">course website</a>.</p>', [], [work(21, 2, "Worksheet 2", 3)], 91.2, "A-"),
        ("3", "Water Systems", "CIVE 310", "<h4>Grading</h4><ul><li>Problem sets: 25%</li><li>Memos: 25%</li><li>Final: 50%</li></ul>", [],
         [work(31, 3, "Problem set 2", 5, f'<p>See the course site for <a href="https://{HYDRO}/cive310/ps2.pdf">this week\'s problems</a>.</p>'), work(32, 3, "Field memo 1", 8, "<p>One page on what you saw at the plant.</p>")], 88.4, "B+"),
        ("4", "Reading the City", "URBS 205", "<p>Bring a notebook.</p>", outside(("Weekly homework", "https://www.webassign.net/login"), ("Class discussion", "https://piazza.com/class/x")), [work(41, 4, "Site note 2", 5, "<p>200 words on one place.</p>")], 96.1, "A"),
        ("5", "College Writing", "ENGL 110", "<p>Three essays.</p>", [], [work(51, 5, "Essay 1 outline", 7, "<p>One page.</p>")], 93.0, "A"),
    ]
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    host = rw.Host(rw.DATA / "school", lambda message: None, clock=lambda: stamp)
    host.hear({"type": "hello", "version": rw.SHIPPED, "sites": [{"site": site, "kind": "canvas", "state": "read", "at": stamp, "why": ""}]})
    for ident, name, code, syllabus, modules, rows, score, grade in courses:
        host.hear({"type": "course", "site": site, "course": {"id": ident, "name": name, "code": code, **term, "weighted": False, "syllabus": syllabus, "modules": modules, "groups": [{"id": f"{ident}1", "name": "Assignments", "weight": 0, "assignments": rows}],
                                                             "enrollments": [{"type": "student", "computed_current_score": score, "computed_current_grade": grade}]}})
    host.hear({"type": "read", "site": site, "kind": "canvas", "listed": [one[0] for one in courses]})


SEEN = """JSON.stringify((() => {
  const text = (node) => (node ? node.innerText.trim().replace(/\\s+/g, " ") : "");
  const all = (pick) => [...document.querySelectorAll(pick)].map(text);
  return { say: text(document.querySelector("#content .h-say")), week: text(document.querySelector("#content .h-week")), needs: all("#content .needs .need"), offers: all("#content .due > .cw-offer"), news: all("#content .home-news .news-row"),
    rows: [...document.querySelectorAll("#content .due-row")].map((one) => [text(one.querySelector(".due-title > span")), text(one.querySelector(".due-when")), text(one.querySelector(".due-tag.sort")), text(one.querySelector(".due-status"))]),
    list: all(".cw-list .cw-title"), title: text(document.querySelector(".cw-detail h2")), crumb: text(document.querySelector(".cw-detail .cw-crumb")), stand: text(document.querySelector(".cw-stand")), acts: all(".cw-acts button"), tabs: all(".cw-tabs button"),
    from: all(".web-from"), offered: all(".cw-main .cw-offer"), questions: document.querySelectorAll(".cw-sheet > .cw-qa").length, pages: [...document.querySelectorAll(".cw-main .site-paper img")].map((one) => one.naturalWidth > 0),
    heads: all(".cw-course-page .cw-head"), found: all(".web-found .web-find"), differs: all(".web-differs"), sites: all(".cw-file.web-site"), parts: all(".cw-gpart-head"), syllabus: all(".cw-syllabus .cw-file"), rule: text(document.querySelector(".air")),
    dialog: text(document.querySelector("#layer .dialog")), ticks: document.querySelectorAll("#layer .dialog input:checked").length, cards: all(".conn h2"), card: all(".web-of"), errors: window.__errors || [],
    wide: document.documentElement.scrollWidth > document.documentElement.clientWidth || [...document.querySelectorAll(".cw-top, .web-found, .web-list, .cw-course-body, .cw-file.web-site, .dialog")].some((one) => one.scrollWidth > one.clientWidth + 1), size: [innerWidth, innerHeight] };
})())"""


def press(window, label, where="#content button", nth=0):
    rw.js(window, f"[...document.querySelectorAll({rw.q(where)})].filter((one) => one.innerText.trim().replace(/\\s+/g, ' ') === {rw.q(label)})[{nth}].click()")
    rw.time.sleep(0.7)


def course(window, name):
    rw.js(window, f"window.noir.coursework.toCourse({{ name: {rw.q(name)}, of: 'canvas' }})")
    rw.time.sleep(1.0)


def play(window, bridge):
    global SKEW
    mine = bridge._connections
    mine._sites_sleep = lambda seconds: rw.time.sleep(0.12)
    mine.hear(lambda told: window.evaluate_js(f"window.noir.connections.heard({rw.json.dumps(told)})"))
    rw.wait_for(window, "window.noir && window.noir.app && window.noir.connections.told() ? 'yes' : ''")
    rw.js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); window.addEventListener('unhandledrejection', (e) => window.__errors.push(String(e.reason)))")
    rw.js(window, "window.noir.starter.skipAll(); for (const one of window.noir.courses.missing()) window.noir.courses.make(one, '')")
    rw.go(window, "home")
    first = rw.seen(window, "home, before")
    rw.picture(window, "1-home-before")
    rw.check("Home says which courses keep work on a website of their own, and nothing has been asked of any", len(first["offers"]) == 1 and "MATH 240 and CIVE 310 keep work on websites of their own" in first["offers"][0] and not ASKED, first["offers"])
    press(window, "Choose what Noir may read")
    asked = rw.seen(window, "the one yes")
    rw.picture(window, "2-the-one-yes", 0.03)
    rw.check("The yes is asked site by site, with what is read and what Noir leaves alone", asked["ticks"] == 2 and all(word in asked["dialog"] for word in (MATH, HYDRO, "publisher homework", "a class discussion board", "Never your name")) and not ASKED, asked["dialog"])
    press(window, "Read them", "#layer .dialog button")
    rw.wait_for(window, "(window.noir.sites.told().sites.length === 2 && window.noir.sites.told().sites.every((one) => one.state === 'read' && !one.busy)) ? 'yes' : ''", 30)
    rw.time.sleep(0.8)
    home = rw.seen(window, "home, read")
    rw.picture(window, "3-home-read")
    rw.check("Home says there are dates to look at once, and lists none of them yet", len(home["needs"]) == 1 and home["needs"][0].startswith("MATH 240: look over what its website lists 3 things Canvas") and not any(row[0] == "Problem set 3" for row in home["rows"]) and not home["offers"], [home["needs"], home["rows"]])
    rw.check("Only the two sites were asked, and only for their own pages", {url.split("/")[2] for url in ASKED} == {MATH, HYDRO} and len(ASKED) == 7, ASKED)
    press(window, "Look")
    rw.time.sleep(1.0)
    page = rw.seen(window, "the course")
    rw.picture(window, "4-what-it-found")
    rw.check("The course's page shows what the website lists that Canvas doesn't, each with the page's own words, and the day the two differ", len(page["found"]) == 3 and "Problem set 3 due" in page["found"][0] and len(page["differs"]) == 1 and "Worksheet 2" in page["differs"][0], [page["found"], page["differs"]])
    rw.check("Its syllabus came from the website too: the parts of the grade, and its rule on AI", [part.split(" 3")[0].split(" 4")[0] for part in page["parts"]] == ["Weekly problems", "Midterms", "Final"] and "may not use AI" in page["rule"] and any(MATH in line for line in page["syllabus"]), [page["parts"], page["syllabus"], page["rule"]])
    rw.js(window, "[...document.querySelectorAll('.cw-course-page .cw-head')].find((one) => /uses/i.test(one.innerText)).scrollIntoView()")
    rw.picture(window, "5-what-it-uses", 0.05)
    rw.check("Under what the course uses, its website says how it stands", any(line.startswith(MATH) and "4 pages" in line and "Stop reading it" in line for line in page["sites"]), page["sites"])
    press(window, "Add them")
    rw.time.sleep(0.8)
    rw.go(window, "home")
    after = rw.seen(window, "home, added")
    rw.picture(window, "6-home-added")
    row = next((row for row in after["rows"] if row[0] == "Problem set 3"), ["", "", "", ""])
    rw.check("Then they are on the list, under the part of the grade they are, and say only the website has them", row[2] == "Weekly problems" and row[3].startswith("Only on its website") and not after["needs"], [row, after["needs"], after["week"]])
    rw.open_thing(window, "Problem set 2")
    rw.wait_for(window, "document.querySelector('.cw-main .site-paper img') ? 'yes' : ''", 20)
    rw.time.sleep(0.6)
    sheet = rw.seen(window, "questions from the site")
    rw.picture(window, "7-questions-from-the-site")
    rw.check("An assignment that only says to see the course site shows its three questions as they look there, and where they are from", sheet["questions"] == 3 and len(sheet["pages"]) == 3 and all(sheet["pages"]) and HYDRO in sheet["from"][0], [sheet["questions"], sheet["from"]])
    rw.open_thing(window, "Problem set 3")
    rw.time.sleep(0.8)
    own = rw.seen(window, "only on the website")
    rw.picture(window, "8-only-on-the-website")
    rw.check("One only the website lists shows its questions too, with the page it is from a press away", own["questions"] == 2 and "The page says" in rw.js(window, "document.querySelector('.cw-detail').innerText") and "Open the page it's from" in own["acts"] and "Mark done" in own["acts"] and "COURSE WEBSITE" in own["crumb"].upper(), [own["questions"], own["acts"], own["crumb"]])
    rw.open_thing(window, "Worksheet 2")
    press(window, "Use that one")
    turned = rw.seen(window, "the website's date")
    rw.check("Where the two differ, the student can go by the website's day", "goes by the course" in rw.js(window, "document.querySelector('.cw-detail').innerText") and mine._marks["dates"] == {"canvas:assignment:21": "site"}, turned["stand"])
    SKEW = timedelta(days=1)
    mine._now = now
    before = len(ASKED)
    mine.read_sites()
    rw.js(window, f"(() => {{ const was = Date.now; Date.now = () => was() + {int(SKEW.total_seconds() * 1000)}; window.noir.app.render(); }})()")
    rw.go(window, "home")
    later = rw.seen(window, "home, a day later")
    rw.picture(window, "9-a-day-later")
    rw.check("A day later it is read once more: what is new says so, and a date that moved is told", len(ASKED) > before and any(line.startswith("Problem set 5 was posted") for line in later["news"]) and any(line.startswith("Midterm 1 moved to") for line in later["news"]), later["news"])
    rw.go(window, "connections")
    cards = rw.seen(window, "connections")
    rw.js(window, "[...document.querySelectorAll('.conn')].find((one) => /Course websites/.test(one.innerText)).scrollIntoView()")
    rw.picture(window, "10-connections", 0.1)
    rw.check("The Connections page lists each site, with one press that ends it all", "Course websites" in cards["cards"] and len(cards["card"]) == 2, cards["card"])
    course(window, "MATH 240")
    window.resize(1000, 700)
    rw.time.sleep(1.0)
    small = rw.seen(window, "smaller")
    rw.picture(window, "11-smaller")
    window.resize(720, 640)
    rw.time.sleep(1.0)
    least = rw.seen(window, "smallest")
    rw.check("Nothing runs off the side at two smaller sizes, and no error on the page", not small["wide"] and not least["wide"] and not any(one.get("wide") or one.get("errors") for one in rw.report["seen"].values()), [small["size"], least["size"], least["errors"]])


rw.SEEN, rw.hand_over, rw.play = SEEN, hand_over, play
rw.Connections = functools.partial(rw.Connections, get=internet)
if __name__ == "__main__":
    sys.exit(rw.main())
