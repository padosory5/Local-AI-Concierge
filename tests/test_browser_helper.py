"""The helper in the user's own browser, and the small program it hands Noir what it read through (23 December 2026).

The helper's background script is played with no browser by tests/browser_helper.js: a stand-in for the browser's own
calls and a made-up Canvas. What matters most is what it may never do: ask anything but a few of the site's own list
addresses, post, follow a site elsewhere, read a site the user didn't allow, or go on after a site turned it away.
The small program (concierge/browser/host.py) and Noir's side (concierge/browser) are played as they are, on a
temporary folder and a registry kept in memory. Without Node the script's tests are skipped."""

import base64
import hashlib
import io
import json
import re
import shutil
import struct
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from concierge import browser
from concierge.browser import HOST_NAME, SHIPPED, STATES, Helper, MemoryRegistry, extension_dir
from concierge.browser import host as hosting
from concierge.browser.host import EXTENSION_ID, ORIGIN, Host, site_dir

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("browser_helper.js")
HELPER = extension_dir()
SITE = "https://canvas.school.test"
ALLOWED = [SITE + "/*"]
STORE = "https://cluster.inscloudgate.net"
NOW = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)
MAY_ASK = re.compile(r"^https://canvas\.school\.test/api/v1/(?:users/self|courses\?[^/]*|courses/\d+/assignment_groups\?[^/]*|courses/\d+/modules\?[^/]*|courses/\d+/tabs\?[^/]*|courses/\d+/pages\?[^/]*|courses/\d+/files/\d+)$")


def work(ident, name, **more):
    return {"id": str(ident), "name": name, "description": f"<p>What {name} asks.</p>", "due_at": "2026-12-28T23:59:00Z", "points_possible": 20, "submission_types": ["online_upload"],
            "html_url": f"{SITE}/courses/1/assignments/{ident}", "allowed_attempts": -1, "secret_field": "never handed on",
            "submission": {"workflow_state": "graded", "score": 18, "submitted_at": "2026-12-20T10:00:00Z", "missing": False, "late": False, "excused": False, "grader_id": 5}, **more}


LAB_IN = {"workflow_state": "graded", "score": 18, "submitted_at": "2026-12-20T10:00:00Z", "missing": False, "late": False, "excused": False, "grader_id": 5}
COURSES = [{"id": "1", "name": "Introductory Biology", "course_code": "BIO 201", "term": {"name": "Winter 2027"}, "syllabus_body": "<p>Labs on Thursday.</p>", "apply_assignment_group_weights": True,
            "enrollments": [{"type": "student", "computed_current_score": 91.4, "computed_current_grade": "A-", "user_id": 77}], "uuid": "never handed on"},
           {"id": "2", "name": "Calculus II", "course_code": "MATH 240", "term": {"name": "Winter 2027"}, "syllabus_body": "", "enrollments": []}]
# A course's own menu and its own pages, as the site lists them.
TABS = [{"id": "home", "html_url": "/courses/1", "label": "Home", "type": "internal", "position": 1, "visibility": "public"},
        {"id": "syllabus", "html_url": "/courses/1/assignments/syllabus", "label": "Syllabus", "type": "internal", "position": 2},
        {"id": "context_external_tool_4", "html_url": "/courses/1/external_tools/4", "label": "Gradescope", "type": "external", "made_up": "never handed on"},
        {"id": "context_external_tool_9", "html_url": "/courses/1/external_tools/9", "label": "Panopto Recordings", "type": "external", "hidden": True}, "not a tab"]
PAGES = [{"page_id": 3, "url": "week-8-notes", "title": "Week 8 notes", "body": "<p>Notes on membranes.</p>", "front_page": False, "editing_roles": "teachers"},
         {"page_id": 1, "url": "welcome", "title": "Welcome", "body": "<p>Welcome to BIO 201.</p>", "front_page": True, "last_edited_by": {"display_name": "never handed on"}}]
LISTS = {"1": {"tabs": TABS, "pages": PAGES, "assignment_groups": [{"id": "11", "name": "Labs", "group_weight": 30, "rules": {"drop_lowest": 1, "never_drop": [3, "not a number"], "made_up": "never handed on"},
                                      "assignments": [work(3, "Lab report 3", grading_type="points", lock_at="2027-01-03T07:59:00Z", allowed_extensions=["pdf", "docx"], group_category_id=5, submission={**LAB_IN, "attempt": 2, "extra_attempts": 1}), work(4, "Quiz 6", submission_types=["online_quiz"], is_quiz_assignment=True, omit_from_final_grade=True)]}],
               "modules": [{"name": "Week 8", "items": [{"title": "Lab 3 handout", "type": "File", "html_url": f"{SITE}/courses/1/modules/items/2", "content_id": 71},
                                                         {"title": "Before you come", "type": "Page", "html_url": f"{SITE}/courses/1/modules/items/3", "content_id": 72}]}]},
         "2": {"assignment_groups": [{"id": "21", "name": "Problem sets", "group_weight": 0, "assignments": [work(9, "Problem set 9", external_tool_tag_attributes={"url": "https://www.gradescope.com/launch"})]}], "modules": [],
               "tabs": [], "pages": []}}


def whole(*courses):
    """What a reading asks of the site: who is there, the courses, the ones that are over, then each course read whole: its work, its materials, its menu, its pages."""
    return ["/api/v1/users/self", "/api/v1/courses", "/api/v1/courses", *(f"/api/v1/courses/{course}/{which}" for course in courses for which in ("assignment_groups", "modules", "tabs", "pages"))]
CANVAS = {"courses": COURSES, "lists": LISTS}
# NOW is 23 December 2026. Fall 2026 is in progress here (to the end of December), Spring 2026 is long over, Winter 2027 is to come.
FALL = {"id": 3, "name": "Fall 2026", "start_at": "2026-09-30T07:00:00Z", "end_at": "2026-12-31T08:00:00Z"}
SPRING = {"id": 1, "name": "Spring 2026", "start_at": "2026-03-30T07:00:00Z", "end_at": "2026-06-12T07:00:00Z"}
TERMED = [{**COURSES[0], "term": FALL, "hide_final_grades": True},
          {"id": "5", "name": "General Chemistry", "course_code": "CHEM 142", "term": SPRING, "syllabus_body": "<p>An old syllabus.</p>",
           "enrollments": [{"type": "student", "computed_current_score": 86.2, "computed_final_score": 85.0, "computed_final_grade": "B"}]},
          {"id": "8", "name": "Electronics", "course_code": "ELEC 110", "term": {"id": 4, "name": "Winter 2027", "start_at": "2027-01-04T08:00:00Z", "end_at": "2027-03-20T07:00:00Z"}, "enrollments": []},
          # No term dates: the course's own are gone by.
          {"id": "9", "name": "Summer Seminar", "course_code": "SEM 1", "term": {"id": 9, "name": "Default Term"}, "start_at": "2026-06-20T07:00:00Z", "end_at": "2026-08-20T07:00:00Z", "enrollments": []}]
FINISHED = [{"id": "6", "name": "Mechanics", "course_code": "PHYS 151", "term": SPRING, "enrollments": [{"type": "student", "computed_final_score": 91.0, "computed_final_grade": "A-"}]},
            {"id": "5", "name": "General Chemistry", "course_code": "CHEM 142", "term": SPRING, "enrollments": []}]
ENDED = {"id": "7", "name": "Statistics", "course_code": "STAT 220", "term": {"id": 3, "name": "Fall 2026", "start_at": "2026-09-30T07:00:00Z", "end_at": "2026-12-20T08:00:00Z"}, "syllabus_body": "<p>Exams 60%, homework 40%.</p>",
         "enrollments": [{"type": "student", "computed_current_score": 98.9, "computed_final_score": 98.9}]}
# What the student typed at the site as their own answers, which its lists carry anyway (25 December 2026).
MINE = {"workflow_state": "graded", "score": 9, "submitted_at": "2026-12-20T10:00:00Z", "user_id": 77}
TYPED = {"1": {**{name: [] for name in ("modules", "tabs", "pages")}, "assignment_groups": [{"id": "11", "name": "Writing", "assignments": [
    work(3, "Reading response 1", submission={**MINE, "submission_type": "online_text_entry", "body": "<p>I don't buy it.</p>"}),
    work(4, "Quiz 6", submission_types=["online_quiz"], submission={**MINE, "submission_type": "online_quiz", "body": "user: 77, quiz: 4, score: 9"}),
    work(5, "Discussion 3", submission_types=["discussion_topic"], submission={**MINE, "submission_type": "discussion_topic", "body": None, "discussion_entries": [
        {"id": 1, "user_id": 77, "message": "<p>I take the 44.</p>"}, {"id": 2, "user_id": 78, "message": "<p>Somebody else's.</p>"}, {"id": 3, "message": "<p>Nobody's name on it.</p>"}, "no entry", {"id": 4, "user_id": 77, "message": "  "},
        *({"id": 10 + n, "user_id": 77, "message": f"<p>Reply {n}</p>"} for n in range(8))]}),
    work(6, "Discussion 4", submission_types=["discussion_topic"], submission={"workflow_state": "graded", "submission_type": "discussion_topic", "discussion_entries": [{"id": 9, "user_id": 77, "message": "<p>Whose is this?</p>"}]}),
    work(7, "Lab report 3", submission={**MINE, "submission_type": "online_upload", "body": "a file came instead"}),
    work(8, "Essay 1", submission={**MINE, "submission_type": "online_text_entry", "body": "w" * 50_000}),
    work(9, "Essay 2", submission=None)]}]}}
TYPES = {"courses": COURSES[:1], "lists": TYPED}
READ = {"sites": {SITE: {"kind": "canvas", "state": "read", "at": "2026-12-23T08:59:00.000Z", "why": "", "read": int(NOW.timestamp() * 1000) - 60_000, "tried": int(NOW.timestamp() * 1000) - 60_000, "next": 0}}}
WAITING = {"sites": {SITE: {"kind": "canvas", "state": "waiting", "at": "", "why": "", "read": 0, "tried": 0, "next": 0}}}
FILE = {"display_name": "Lab 3 handout.pdf", "filename": "lab3.pdf", "content-type": "application/pdf", "size": 9, "url": f"{STORE}/files/5/download?token=made-up"}

LOOK = {"id": "a" * 32, "site": SITE, "course": "1"}
FILL = {"id": "b" * 32, "site": SITE, "course": "1", "assignment": "3", "user": "77", "title": "Lab report 3", "says": "Version 2", "html": "<p>I'd take the 44.</p>"}

PLAYS = {
    "reads": {"canvas": CANVAS, "allowed": ALLOWED, "kept": WAITING},
    "signed out": {"canvas": {**CANVAS, "how": "signed_out"}, "allowed": ALLOWED, "kept": WAITING},
    "sent to the sign-in": {"canvas": {**CANVAS, "how": "signed_out", "redirects": True}, "allowed": ALLOWED, "kept": WAITING},
    "turned away": {"canvas": {**CANVAS, "how": "person"}, "allowed": ALLOWED, "kept": WAITING,
                    "steps": [{"mark": "after"}, {"minutes": 45, "alarm": True}, {"orders": {"read": 3}}, {"mark": "pressed"}, {"popup": {"noir": "read", "origin": SITE}}]},
    "slowed": {"canvas": {**CANVAS, "how": "slow"}, "allowed": ALLOWED, "kept": WAITING,
               "steps": [{"mark": "after"}, {"minutes": 45, "alarm": True}, {"orders": {"read": 3}}, {"mark": "an hour on"}, {"minutes": 20, "alarm": True}]},
    "not canvas": {"canvas": {**CANVAS, "how": "other"}, "allowed": ALLOWED, "kept": WAITING},
    "unreached": {"canvas": {**CANVAS, "down": True}, "allowed": ALLOWED, "kept": WAITING, "steps": [{"mark": "after"}, {"minutes": 5, "alarm": True}, {"mark": "half an hour on"}, {"minutes": 30, "alarm": True}]},
    "pages": {"canvas": {**CANVAS, "per": 1}, "allowed": ALLOWED, "kept": WAITING},
    "a next page elsewhere": {"canvas": {**CANVAS, "per": 1, "nextElsewhere": True}, "allowed": ALLOWED, "kept": WAITING},
    "one list refused": {"canvas": {"courses": COURSES, "lists": {"1": {"assignment_groups": "refused", "modules": LISTS["1"]["modules"], "tabs": TABS}, "2": {}}}, "allowed": ALLOWED, "kept": WAITING},
    "not allowed": {"canvas": CANVAS, "allowed": [], "kept": WAITING, "steps": [{"orders": {"read": 2, "files": [{"site": SITE, "course": "1", "file": "5"}]}}]},
    "set by hand": {"canvas": CANVAS, "steps": [{"allow": ALLOWED}, {"minutes": 45, "alarm": True}]},
    "asked then allowed": {"canvas": CANVAS, "steps": [{"popup": {"noir": "asking", "origin": SITE}}, {"mark": "asked"}, {"allow": ALLOWED + [STORE.replace("cluster", "*") + "/*"]}]},
    "taken back": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "steps": [{"takeBack": ALLOWED}, {"mark": "taken"}, {"orders": {"read": 9}}, {"minutes": 45, "alarm": True}]},
    "stays quiet": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "steps": [{"minutes": 10, "alarm": True}, {"mark": "half an hour"}, {"minutes": 25, "alarm": True}]},
    "noir asks": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "steps": [{"orders": {"read": 1}}, {"mark": "again"}, {"orders": {"read": 1}}, {"alarm": True}]},
    "paused": {"canvas": CANVAS, "allowed": ALLOWED, "kept": {**READ, "paused": True},
               "steps": [{"orders": {"read": 4, "files": [{"site": SITE, "course": "1", "file": "5"}]}}, {"minutes": 45, "alarm": True}, {"mark": "pressed"}, {"popup": {"noir": "read", "origin": SITE}}]},
    "a file": {"canvas": {**CANVAS, "files": {"1/5": FILE}, "stores": {f"{STORE}/files/5/download": "%PDF-made"}}, "allowed": ALLOWED, "kept": READ,
               "steps": [{"orders": {"files": [{"site": SITE, "course": "1", "file": "5"}]}}]},
    "a file kept elsewhere": {"canvas": {**CANVAS, "files": {"1/5": {**FILE, "url": "https://files.elsewhere.test/5"}}}, "allowed": ALLOWED, "kept": READ,
                              "steps": [{"orders": {"files": [{"site": SITE, "course": "1", "file": "5"}]}}]},
    "a file sent on elsewhere": {"canvas": {**CANVAS, "files": {"1/5": FILE}, "stores": {f"{STORE}/files/5/download": "<html>Sign in</html>"}, "sentOn": "https://sso.elsewhere.test/login"}, "allowed": ALLOWED, "kept": READ,
                                 "steps": [{"orders": {"files": [{"site": SITE, "course": "1", "file": "5"}]}}]},
    "a file too big": {"canvas": {**CANVAS, "files": {"1/5": {**FILE, "size": 50_000_000}}}, "allowed": ALLOWED, "kept": READ, "steps": [{"orders": {"files": [{"site": SITE, "course": "1", "file": "5"}]}}]},
    "a file gone": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "steps": [{"orders": {"files": [{"site": SITE, "course": "1", "file": "5"}]}}]},
    "files of other sites": {"canvas": {**CANVAS, "files": {"1/5": FILE}}, "allowed": ALLOWED, "kept": READ,
                             "steps": [{"orders": {"files": [{"site": "https://other.school.test", "course": "1", "file": "5"}, {"site": SITE, "course": "1/../2", "file": "5"}, {"site": SITE, "course": "1", "file": "5?x=1"},
                                                             {"site": SITE + "/api/v1/users", "course": "1", "file": "5"}]}}]},
    "files wait while signed out": {"canvas": {**CANVAS, "files": {"1/5": FILE}}, "allowed": ALLOWED, "kept": {"sites": {SITE: {**READ["sites"][SITE], "state": "signed_out"}}},
                                    "steps": [{"orders": {"files": [{"site": SITE, "course": "1", "file": "5"}]}}]},
    "a web page asks": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ,
                        "steps": [{"popup": {"noir": "forget", "origin": SITE}, "sender": {"id": "another-extension", "url": "chrome-extension://another/popup.html"}},
                                  {"popup": {"noir": "read", "origin": SITE}, "sender": {"id": EXTENSION_ID, "url": SITE + "/courses", "tab": {"id": 1}}},
                                  {"fromNoir": {"type": "fetch", "url": "https://elsewhere.test/secret"}}, {"fromNoir": {"type": "orders", "read": 0, "files": [{"site": SITE, "course": "1", "file": "5", "url": "https://elsewhere.test/x"}]}}]},
    "forgotten": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "steps": [{"popup": {"noir": "forget", "origin": SITE}}, {"orders": {"read": 5}}]},
    "no noir": {"canvas": CANVAS, "allowed": ALLOWED, "kept": WAITING, "host": False, "steps": [{"popup": {"noir": "state"}}, {"popup": {"noir": "read", "origin": SITE}}, {"alarm": True}, {"minutes": 45, "alarm": True}]},
    "noir goes": {"canvas": CANVAS, "allowed": ALLOWED, "kept": WAITING, "loseAt": 5, "steps": [{"mark": "back"}, {"back": True, "minutes": 2, "alarm": True}, {"alarm": True}]},
    # The line goes at the very end: the last course has no list to hand over, so the first thing that can't be sent is the reading's own end.
    "noir goes at the end": {"canvas": {"courses": COURSES, "lists": {"1": LISTS["1"], "2": {}}}, "allowed": ALLOWED, "kept": WAITING, "loseAt": 11},  # at the reading's last question
    # Terms (23 December 2026). The site still lists as open a course of a term long over; it lists two that are over by its own
    # word; one of this term; and one of a term still to come. Only the last two are read whole.
    "terms": {"canvas": {"courses": TERMED, "finished": FINISHED, "lists": {"1": LISTS["1"], "5": LISTS["2"], "8": LISTS["2"], "9": LISTS["2"]}}, "allowed": ALLOWED, "kept": WAITING},
    "between terms": {"canvas": {"courses": [TERMED[1], {**TERMED[0], "term": {"id": 3, "name": "Fall 2026", "start_at": "2026-09-30T07:00:00Z", "end_at": "2026-12-19T08:00:00Z"}}],
                                 "lists": {"1": LISTS["1"], "5": LISTS["2"], "8": LISTS["2"]}}, "allowed": ALLOWED, "kept": WAITING},
    # A course the site calls over since three days ago is still read whole; one over since last spring is not.
    "ended lately": {"canvas": {"courses": COURSES[:1], "finished": [ENDED, *FINISHED], "lists": {"1": LISTS["1"], "7": {**LISTS["2"], "tabs": TABS[:1]}}}, "allowed": ALLOWED, "kept": WAITING},
    # A reading that ends at a course's own menu or pages, like at any list: signed out there, or asked to prove a person is there.
    "signed out at the menu": {"canvas": {"courses": COURSES, "lists": {"1": {**LISTS["1"], "tabs": "signed_out"}, "2": LISTS["2"]}}, "allowed": ALLOWED, "kept": WAITING},
    "a person at the pages": {"canvas": {"courses": COURSES, "lists": {"1": {**LISTS["1"], "pages": "person"}, "2": LISTS["2"]}}, "allowed": ALLOWED, "kept": WAITING},
    # A course that ended lately and that the site no longer lets the student into is not read whole.
    "ended and shut": {"canvas": {"courses": COURSES[:1], "finished": [{**ENDED, "access_restricted_by_date": True}], "lists": {"1": LISTS["1"], "7": LISTS["2"]}}, "allowed": ALLOWED, "kept": WAITING},
    "finished refused": {"canvas": {**CANVAS, "finished": "refused"}, "allowed": ALLOWED, "kept": WAITING},
    "finished asks for a person": {"canvas": {**CANVAS, "finished": "person"}, "allowed": ALLOWED, "kept": WAITING},
    # One course looked at again after its hand-in page was opened, and an answer put in a page's box (25 December 2026).
    "looks again": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "steps": [{"orders": {"looks": [LOOK]}}, {"mark": "told again"}, {"orders": {"looks": [LOOK]}}, {"mark": "another"}, {"orders": {"looks": [LOOK, {**LOOK, "id": "c" * 32, "course": "2"}]}}]},
    "looks signed out": {"canvas": {**CANVAS, "how": "signed_out"}, "allowed": ALLOWED, "kept": READ, "steps": [{"orders": {"looks": [LOOK]}}]},
    "looks where it may not": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "steps": [{"orders": {"looks": [{**LOOK, "course": "1/files"}, {**LOOK, "site": "https://other.school.test"}, {**LOOK, "id": "short"}, "no order"]}}]},
    "fills": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "page": {"says": ["wait", "wait", "filled"]}, "steps": [{"orders": {"fill": FILL}}, {"orders": {"fill": FILL, "read": 0}}, {"orders": {"fill": {**FILL}}}]},
    **{f"fills: {how}": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "page": {"says": ["wait", how]}, "steps": [{"orders": {"fill": FILL}}]} for how in ("written", "timed", "failed")},
    "fills: a page that can't be written on yet": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "page": {"says": ["throws", "filled"]}, "steps": [{"orders": {"fill": FILL}}]},
    "fills: no box": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "page": {"says": ["wait"]}, "steps": [{"orders": {"fill": FILL}}]},
    "fills: somebody else": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "steps": [{"orders": {"fill": {**FILL, "user": "78"}}}]},
    "fills: signed out": {"canvas": {**CANVAS, "how": "signed_out"}, "allowed": ALLOWED, "kept": READ, "steps": [{"orders": {"fill": FILL}}]},
    "fills: turned away": {"canvas": {**CANVAS, "how": "person"}, "allowed": ALLOWED, "kept": READ, "steps": [{"orders": {"fill": FILL}}]},
    "fills: gone elsewhere": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "page": {"at": [{}, {"url": f"{SITE}/courses/1/quizzes/3"}], "says": ["wait", "filled"]}, "steps": [{"orders": {"fill": FILL}}]},
    "fills: another assignment": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "page": {"at": [{"url": f"{SITE}/courses/1/assignments/33"}]}, "steps": [{"orders": {"fill": FILL}}]},
    "fills: another site": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "page": {"at": [{"url": "https://elsewhere.test/courses/1/assignments/3"}]}, "steps": [{"orders": {"fill": FILL}}]},
    "fills: closed": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "page": {"at": [{}, {"gone": True}], "says": ["wait"]}, "steps": [{"orders": {"fill": FILL}}]},
    "fills: still loading": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "page": {"at": [{"status": "loading"}]}, "steps": [{"orders": {"fill": FILL}}]},
    **{f"fills nothing: {why}": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, **more} for why, more in {
        "not let in": {"allowed": [], "steps": [{"orders": {"fill": FILL}}]}, "never pressed": {"kept": {}, "steps": [{"orders": {"fill": FILL}}]}, "paused": {"kept": {**READ, "paused": True}, "steps": [{"orders": {"fill": FILL}}]},
        "not whole": {"steps": [{"orders": {"fill": {**FILL, **odd, "id": f"{at:032x}"}}} for at, odd in enumerate([{"course": "1/../2"}, {"assignment": "3?x=1"}, {"user": ""}, {"title": " "}, {"html": ""}, {"html": 7}, {"html": "x" * 120_001},
                                                                                                                 {"site": "http://canvas.school.test"}, {"site": "https://other.school.test"}])] + [{"orders": {"fill": {**FILL, "id": "short"}}}, {"orders": {"fill": "words"}}]}}.items()},
    # Where Noir reads the site another way, the helper is there only to put answers in.
    "only fills": {"canvas": CANVAS, "allowed": ALLOWED, "kept": READ, "first": {"reads": False},
                   "steps": [{"orders": {"reads": False, "read": 4, "files": [{"site": SITE, "course": "1", "file": "5"}], "looks": [LOOK]}}, {"minutes": 45, "alarm": True}, {"popup": {"noir": "state"}}, {"mark": "fill"},
                             {"orders": {"reads": False, "read": 4, "fill": FILL}}, {"mark": "reads"}, {"orders": {"read": 4}}]},
    "typed": {"canvas": TYPES, "allowed": ALLOWED, "kept": WAITING, "first": {"typed": True}},
    "typed and not agreed": {"canvas": TYPES, "allowed": ALLOWED, "kept": WAITING, "steps": [{"mark": "agreed"}, {"orders": {"read": 1, "typed": True}}, {"mark": "taken back"}, {"orders": {"read": 2, "typed": "yes"}}]},
    "left reading": {"canvas": CANVAS, "allowed": ALLOWED, "kept": {"sites": {SITE: {**READ["sites"][SITE], "state": "reading"}}}},
}


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    if not NODE:
        pytest.skip("Node is not installed: the helper's script is not played")
    path = tmp_path_factory.mktemp("helper") / "plays.json"
    path.write_text(json.dumps(PLAYS), encoding="utf-8")
    done = subprocess.run([NODE, str(PLAY), str(path)], capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def asked(one, after=None):
    rows, seen = [], after is None
    for row in one["asked"]:
        if "mark" in row:
            seen = seen or row["mark"] == after
        elif seen:
            rows.append(row)
    return rows


def handed(one, kind, after=None):
    rows, seen = [], after is None
    for row in one["toNoir"]:
        if "mark" in row:
            seen = seen or row["mark"] == after
        elif seen and row.get("type") == kind:
            rows.append(row)
    return rows


def state(one):
    return one["kept"]["sites"][SITE]["state"]


# ------------------------------------------------------------ what it may ask


def test_every_question_in_every_play_is_a_get_of_one_of_the_sites_own_lists_with_the_browsers_sign_in(played):
    for name, one in played.items():
        for row in asked(one):
            assert row["method"] == "GET" and not row["body"], (name, row)
            if row["url"].startswith(SITE):
                assert MAY_ASK.match(row["url"]), (name, row["url"])
                assert row["credentials"] == "include" and row["redirect"] == "manual", (name, row)  # an answer that points elsewhere is not followed
                assert not re.search(r"/assignments/\d+|/quizzes|/submissions|/pages/|/discussion_topics/\d+", row["url"]), (name, row["url"])  # never one thing by itself: the site counts that as opening it
            else:
                assert name in ("a file", "a file sent on elsewhere") and row["url"].startswith("https://"), (name, row["url"])
    assert sum(len(asked(one)) for one in played.values()) > 40  # the plays did ask


def test_a_reading_asks_who_is_signed_in_then_the_courses_then_each_courses_work_and_materials_one_after_another(played):
    one = played["reads"]
    paths = [re.sub(r"\?.*", "", row["url"].replace(SITE, "")) for row in asked(one)]
    assert paths == whole("1", "2")
    assert "include[]=submission" in asked(one)[3]["url"] and "include[]=syllabus_body" in asked(one)[1]["url"] and "include[]=total_scores" in asked(one)[1]["url"]
    # The second list is the courses that are over, by the site's own word: one that ended lately is still read whole, so its syllabus is asked with the list.
    assert "enrollment_state=active" in asked(one)[1]["url"] and "enrollment_state=completed" in asked(one)[2]["url"] and "include[]=term" in asked(one)[2]["url"] and "include[]=syllabus_body" in asked(one)[2]["url"]
    assert "include[]=body" in asked(one)[6]["url"]  # a course's pages come with their words, in the one list
    assert state(one) == "read" and one["kept"]["sites"][SITE]["read"] > 0
    courses = handed(one, "course")
    assert [row["course"]["id"] for row in courses] == ["1", "2"] and all(row["site"] == SITE for row in courses)
    done = handed(one, "read")
    assert len(done) == 1 and done[0]["listed"] == ["1", "2"] and done[0]["kind"] == "canvas" and done[0]["me"] == "77"
    assert [row["type"] for row in one["toNoir"]].index("read") > [row["type"] for row in one["toNoir"]].index("course")
    assert one["toNoir"][0]["type"] == "hello" and one["toNoir"][0]["version"] == SHIPPED


def test_only_named_fields_of_what_the_site_said_are_handed_to_noir(played):
    first = handed(played["reads"], "course")[0]["course"]
    assert set(first) == {"id", "name", "code", "term", "term_start", "term_end", "start", "end", "syllabus", "enrollments", "weighted", "hides_total", "groups", "modules", "tabs", "pages", "trouble"}
    # Its own menu: each line's name, whether it is the site's own or leads to another site, and whether it is hidden. Its pages, the front page first.
    assert first["tabs"] == [{"id": "home", "label": "Home", "type": "internal", "html_url": "/courses/1", "hidden": False}, {"id": "syllabus", "label": "Syllabus", "type": "internal", "html_url": "/courses/1/assignments/syllabus", "hidden": False},
                             {"id": "context_external_tool_4", "label": "Gradescope", "type": "external", "html_url": "/courses/1/external_tools/4", "hidden": False},
                             {"id": "context_external_tool_9", "label": "Panopto Recordings", "type": "external", "html_url": "/courses/1/external_tools/9", "hidden": True}]
    assert first["pages"] == [{"title": "Welcome", "url": "welcome", "front": True, "body": "<p>Welcome to BIO 201.</p>"}, {"title": "Week 8 notes", "url": "week-8-notes", "front": False, "body": "<p>Notes on membranes.</p>"}]
    assert first["code"] == "BIO 201" and first["term"] == "Winter 2027" and first["weighted"] is True and first["syllabus"] == "<p>Labs on Thursday.</p>" and first["hides_total"] is False
    assert first["enrollments"] == [{"type": "student", "computed_current_score": 91.4, "computed_current_grade": "A-", "computed_final_score": None, "computed_final_grade": ""}]
    lab, quiz = first["groups"][0]["assignments"]
    assert first["groups"][0]["weight"] == 30 and first["groups"][0]["rules"] == {"drop_lowest": 1, "drop_highest": 0, "never_drop": ["3"]}
    assert set(lab) == {"id", "name", "description", "due_at", "points_possible", "submission_types", "html_url", "allowed_attempts", "locked_for_user", "lock_explanation", "quiz", "tool", "rubric", "omit", "grading_type",
                        "lock_at", "extensions", "group", "submission"}
    assert lab["lock_at"] == "2027-01-03T07:59:00Z" and lab["extensions"] == ["pdf", "docx"] and lab["group"] is True and quiz["lock_at"] == "" and quiz["extensions"] == [] and quiz["group"] is False  # how it is handed in
    assert lab["omit"] is False and lab["grading_type"] == "points" and quiz["omit"] is True  # left out of the grade, by the site's own word
    assert lab["submission"] == {"workflow_state": "graded", "score": 18, "submitted_at": "2026-12-20T10:00:00Z", "missing": False, "late": False, "excused": False, "attempt": 2, "extra": 1}
    assert lab["quiz"] is False and quiz["quiz"] is True
    assert handed(played["reads"], "course")[1]["course"]["groups"][0]["assignments"][0]["tool"] == "https://www.gradescope.com/launch"
    assert "never handed on" not in json.dumps(played["reads"]["toNoir"])
    assert first["modules"] == [{"name": "Week 8", "items": [{"title": "Lab 3 handout", "type": "File", "html_url": f"{SITE}/courses/1/modules/items/2", "external_url": "", "file": "71"},
                                                           # Only a file says which file it is: a page's own number is none.
                                                           {"title": "Before you come", "type": "Page", "html_url": f"{SITE}/courses/1/modules/items/3", "external_url": "", "file": ""}]}]


def test_nothing_of_a_course_is_kept_in_the_browser(played):
    for name, one in played.items():
        kept = json.dumps(one["kept"])
        for word in ("Biology", "Lab report", "Problem set", "syllabus", "91.4", "Labs on Thursday"):
            assert word not in kept, (name, word)
        assert set(one["kept"]) <= {"sites", "paused", "ordered", "asked", "taken"}, name  # taken: which of Noir's orders were carried out, by their own numbers
        for site in one["kept"].get("sites", {}).values():
            assert set(site) == {"kind", "state", "at", "why", "read", "tried", "next"}, name


# ------------------------------------------------------------ when a site doesn't answer as it should


def test_signed_out_is_one_question_and_nothing_is_handed_over(played):
    for name in ("signed out", "sent to the sign-in"):
        one = played[name]
        assert [row["url"] for row in asked(one)] == [SITE + "/api/v1/users/self"], name
        assert state(one) == "signed_out" and not handed(one, "course") and not handed(one, "read")
        assert handed(one, "status")[-1]["sites"][0]["state"] == "signed_out"


def test_a_site_that_asks_for_a_person_stops_the_helper_until_the_users_own_press(played):
    one = played["turned away"]
    assert state(one) == "stopped"
    first = [row for row in one["asked"] if "mark" not in row][:1]
    assert [row["url"] for row in first] == [SITE + "/api/v1/users/self"]
    between = [row for row in one["asked"][one["asked"].index({"mark": "after"}) + 1: one["asked"].index({"mark": "pressed"})]]
    assert between == []  # not on the timer, and not on Noir's order: half an hour later and asked by Noir, nothing is asked
    assert [row["url"] for row in asked(one, "pressed")] == [SITE + "/api/v1/users/self"]  # the user's press in the helper asks once more
    assert one["kept"]["sites"][SITE]["why"] == "It asked to prove a person is there." and not handed(one, "course")


def test_a_site_that_asks_for_fewer_requests_is_left_alone_for_an_hour(played):
    one = played["slowed"]
    between = one["asked"][one["asked"].index({"mark": "after"}) + 1: one["asked"].index({"mark": "an hour on"})]
    assert between == [] and len(asked(one, "an hour on")) == 1  # 45 minutes on nothing; 65 minutes on, one question
    assert state(one) == "slow"


def test_a_site_that_is_not_what_it_should_be_is_asked_one_question(played):
    one = played["not canvas"]
    assert len(asked(one)) == 1 and state(one) == "not_it" and not handed(one, "course") and not handed(one, "read")


def test_a_site_that_cant_be_reached_is_tried_again_only_half_an_hour_later(played):
    one = played["unreached"]
    between = one["asked"][one["asked"].index({"mark": "after"}) + 1: one["asked"].index({"mark": "half an hour on"})]
    assert state(one) == "unreached" and between == [] and len(asked(one, "half an hour on")) == 1


def test_a_list_is_read_page_by_page_and_a_next_page_at_another_site_is_never_asked(played):
    pages = [row["url"] for row in asked(played["pages"]) if "/api/v1/courses?enrollment_state=active" in row["url"]]
    assert len(pages) == 2 and "page=2" in pages[1]
    assert [row["course"]["id"] for row in handed(played["pages"], "course")] == ["1", "2"]
    other = played["a next page elsewhere"]
    assert all(row["url"].startswith(SITE) for row in asked(other)) and [row["course"]["id"] for row in handed(other, "course")] == ["1"]


def test_a_course_one_of_whose_lists_is_refused_is_handed_over_with_that_said_and_one_with_none_keeps_what_noir_had(played):
    one = played["one list refused"]
    courses = handed(one, "course")
    assert [row["course"]["id"] for row in courses] == ["1"]
    # Each list that couldn't be read is said by itself: its work was refused, and it has no pages of its own (the site says there are none).
    assert courses[0]["course"]["trouble"] == {"groups": "refused", "pages": "gone"} and courses[0]["course"]["groups"] == [] and courses[0]["course"]["modules"] and len(courses[0]["course"]["tabs"]) == 4
    assert handed(one, "read")[0]["listed"] == ["1", "2"] and state(one) == "read"  # course 2 is still listed: Noir keeps what it read of it before


# ------------------------------------------------------------ which sites, and when


def test_a_site_the_user_did_not_allow_is_asked_nothing(played):
    one = played["not allowed"]
    assert asked(one) == [] and "sites" in one["kept"] and SITE not in one["kept"]["sites"]  # and it is forgotten


def test_a_site_let_in_by_hand_in_the_browsers_settings_is_not_read_and_one_pressed_in_the_helper_is(played):
    assert asked(played["set by hand"]) == [] and played["set by hand"]["kept"].get("sites", {}) == {}
    one = played["asked then allowed"]
    assert [row for row in one["asked"][: one["asked"].index({"mark": "asked"})]] == []  # nothing before the browser's own yes
    assert len(asked(one, "asked")) == len(whole("1", "2")) and state(one) == "read" and "asked" not in one["kept"]


def test_a_permission_taken_back_forgets_the_site(played):
    one = played["taken back"]
    assert asked(one) == [] and one["kept"]["sites"] == {} and handed(one, "status")[-1]["sites"] == []
    at_once = [row for row in one["toNoir"][: one["toNoir"].index({"mark": "taken"})] if row.get("type") == "status"]
    assert at_once and at_once[-1]["sites"] == []  # Noir is told as it happens, not at the next reading


def test_it_reads_about_every_half_hour_and_at_once_when_noir_asks_once(played):
    quiet = played["stays quiet"]
    assert quiet["asked"][: quiet["asked"].index({"mark": "half an hour"})] == [] and len(asked(quiet, "half an hour")) == len(whole("1", "2"))
    one = played["noir asks"]
    assert len(one["asked"][: one["asked"].index({"mark": "again"})]) == len(whole("1", "2")) and asked(one, "again") == []  # the same order heard again, and a minute's alarm, read nothing more
    assert one["kept"]["ordered"] == 1


def test_paused_it_reads_nothing_and_fetches_nothing_until_the_user_presses_read(played):
    one = played["paused"]
    assert one["asked"][: one["asked"].index({"mark": "pressed"})] == [] and len(asked(one, "pressed")) == len(whole("1", "2"))
    assert not handed(one, "file")


def test_a_reading_cut_off_by_the_browser_is_read_again(played):
    assert len(asked(played["left reading"])) == len(whole("1", "2")) and state(played["left reading"]) == "read"


# ------------------------------------------------------------ a file, on Noir's order


def test_a_file_is_fetched_only_by_its_course_and_number_from_where_the_site_says_it_is(played):
    one = played["a file"]
    assert [row["url"] for row in asked(one)] == [SITE + "/api/v1/courses/1/files/5", FILE["url"]]
    (file,) = handed(one, "file")
    assert file["site"] == SITE and file["course"] == "1" and file["file"] == "5" and file["name"] == "Lab 3 handout.pdf" and file["mime"] == "application/pdf"
    assert base64.b64decode(file["data"]) == b"%PDF-made"


def test_a_file_that_cant_be_fetched_says_why_in_plain_words(played):
    (elsewhere,) = handed(played["a file kept elsewhere"], "file")
    assert "data" not in elsewhere and "isn't let read" in elsewhere["failed"] and "attach it in Noir" in elsewhere["failed"]
    assert not [row for row in asked(played["a file kept elsewhere"]) if "elsewhere" in row["url"]]  # and nothing is asked of a site they never let it read
    (sent_on,) = handed(played["a file sent on elsewhere"], "file")
    assert "data" not in sent_on and sent_on["failed"] == elsewhere["failed"]  # a sign-in page it was sent on to is no file
    (big,) = handed(played["a file too big"], "file")
    assert big["failed"] == "It is too big for Noir to keep." and len(asked(played["a file too big"])) == 1  # its size is the site's word: it is never downloaded
    (gone,) = handed(played["a file gone"], "file")
    assert gone["failed"] == "The site no longer has this file."


def test_an_order_for_another_site_or_one_that_is_not_two_numbers_asks_nothing(played):
    one = played["files of other sites"]
    assert asked(one) == [] and not handed(one, "file")
    waits = played["files wait while signed out"]
    assert asked(waits) == [] and not handed(waits, "file")


def test_noir_cant_hand_it_an_address_and_only_its_own_window_can_ask_it_anything(played):
    one = played["a web page asks"]
    assert one["answers"][:2] == ["not answered", "not answered"]  # another extension, and a page of the site itself
    assert SITE in one["kept"]["sites"] and one["allowed"] == ALLOWED  # nothing was forgotten
    urls = [row["url"] for row in asked(one)]
    assert all("elsewhere" not in url for url in urls)  # a message that names an address is nothing; an order's own address is ignored
    assert urls[0] == SITE + "/api/v1/courses/1/files/5"


def test_stop_reading_this_site_gives_the_permission_back_and_forgets_it(played):
    one = played["forgotten"]
    assert one["allowed"] == [] and one["kept"]["sites"] == {} and asked(one) == []
    assert one["answers"][0]["sites"] == {}


def test_with_noir_not_set_up_the_helper_says_so_reads_nothing_and_doesnt_start_the_program_over_and_over(played):
    one = played["no noir"]
    assert one["answers"][0]["linked"] is False and one["answers"][1]["linked"] is False and one["toNoir"] == []
    assert asked(one) == []  # what is read is kept nowhere in the browser, so with nobody to hand it to nothing is read
    assert 1 <= one["connects"] <= 2  # once, and once more 45 minutes on: never in a loop


def test_a_reading_noir_did_not_get_whole_is_read_again_when_noir_is_back(played):
    one = played["noir goes"]
    first = one["asked"][: one["asked"].index({"mark": "back"})]
    assert len(first) == len(whole("1"))  # the line had gone, and the reading ended where its first course, read whole, couldn't be handed over
    before = one["toNoir"][: one["toNoir"].index({"mark": "back"})]
    assert {row["type"] for row in before} == {"hello", "status"}  # no course of it reached Noir, and it was not called read
    assert len(asked(one, "back")) == len(whole("1", "2")) and len(handed(one, "read", "back")) == 1 and len(handed(one, "course", "back")) == 2 and state(one) == "read"
    end = played["noir goes at the end"]
    assert len(asked(end)) == len(whole("1", "2")) and [row["course"]["id"] for row in handed(end, "course")] == ["1"] and handed(end, "read") == []
    assert state(end) == "waiting" and end["kept"]["sites"][SITE]["read"] == 0  # its end never reached Noir, so it is not called read


# ------------------------------------------------------------ one course again, and an answer put in a page


def paths(one, after=None):
    return [re.sub(r"\?.*", "", row["url"].replace(SITE, "")) for row in asked(one, after)]


def hows(one):
    return [row["how"] for row in one["toNoir"] if row.get("type") == "filled"]


def test_one_course_is_looked_at_again_on_noirs_order_once_and_nothing_else_of_the_site_is_asked(played):
    one = played["looks again"]
    assert paths(one) == [path for course in ("1", "2") for path in ("/api/v1/users/self", f"/api/v1/courses/{course}/assignment_groups")]
    assert [row for row in one["asked"] if "mark" in row or True][2] == {"mark": "told again"}  # the same order told again is not carried out again
    looks = handed(one, "look")
    assert [(row["site"], row["course"], row["me"]) for row in looks] == [(SITE, "1", "77"), (SITE, "2", "77")] and looks[0]["groups"] == handed(played["reads"], "course")[0]["course"]["groups"]
    assert not handed(one, "course") and not handed(one, "read") and one["kept"]["sites"][SITE]["read"] == READ["sites"][SITE]["read"]  # it is no reading
    out = played["looks signed out"]
    assert paths(out) == ["/api/v1/users/self"] and state(out) == "signed_out" and not handed(out, "look")
    assert played["looks where it may not"]["asked"] == []


def test_an_answer_is_put_in_the_hand_in_page_once_on_the_users_press(played):
    one = played["fills"]
    assert paths(one) == ["/api/v1/users/self"]  # one question: whether it is the same person
    assert one["did"][:2] == [{"opened": f"{SITE}/courses/1/assignments/3#submit", "active": True}, {"window": 7, "focused": True}]  # an address made of numbers alone, in the browser the user has in front of them
    ran = [row for row in one["did"] if "ran" in row]
    assert [row["ran"] for row in ran] == ["putIn"] * 3 and all(row["world"] == "MAIN" and row["tab"] == 41 and row["args"] == [{"title": "Lab report 3", "html": FILL["html"]}] for row in ran)
    assert [row["strip"] for row in one["did"] if "strip" in row] == ["Your answer goes in the box as soon as this page shows it. Press Start Assignment or Text Entry if you see it.",
                                                                      "Version 2 of Lab report 3 is in the box below. Read it, then press Submit yourself. Noir can't."]
    assert all(row["world"] == "ISOLATED" for row in one["did"] if "strip" in row)
    assert hows(one) == ["opened", "filled"]  # the order came three times and was carried out once
    assert "I'd take the 44" not in json.dumps(one["kept"]) and one["kept"]["taken"] == [FILL["id"]]  # the answer is not kept in the browser


def test_whatever_doesnt_match_is_left_alone_and_noir_is_told_which(played):
    for name, how in {"written": "written", "timed": "timed", "failed": "failed", "a page that can't be written on yet": "filled", "no box": "no_box", "still loading": "no_box", "turned away": "no_box"}.items():
        one = played[f"fills: {name}"]
        assert hows(one) == ["opened", how], name
        assert [row for row in one["did"] if "strip" in row], name  # and the page says so
    for name, how in {"somebody else": "person", "signed out": "signed_out", "another assignment": "other", "another site": "other"}.items():
        one = played[f"fills: {name}"]
        assert hows(one) == ["opened", how] and not [row for row in one["did"] if "ran" in row], name  # nothing was run in the page at all
    assert [row["strip"] for row in played["fills: somebody else"]["did"] if "strip" in row] == ["Someone else is signed in here than in Noir, so Noir puts nothing in."]
    for name, how in {"gone elsewhere": "other", "closed": "no_box"}.items():
        assert hows(played[f"fills: {name}"]) == ["opened", how] and len([row for row in played[f"fills: {name}"]["did"] if "ran" in row]) == 1, name
    assert len([row for row in played["fills: no box"]["did"] if "ran" in row]) == 260 and not [row for row in played["fills: still loading"]["did"] if "ran" in row]


def test_nothing_is_opened_where_the_user_didnt_let_the_helper_in_or_the_order_isnt_whole(played):
    for name in ("not let in", "never pressed", "paused", "not whole"):
        one = played[f"fills nothing: {name}"]
        assert one["did"] == [] and one["asked"] == [] and hows(one) == [], name


def test_where_noir_reads_the_site_another_way_the_helper_reads_nothing_and_still_fills(played):
    one = played["only fills"]
    assert one["asked"][0] == {"mark": "fill"} and paths(one, "fill")[0] == "/api/v1/users/self" and hows(one) == ["opened", "filled"]
    told = one["answers"][0]
    assert told["reads"] is False and told["stores"] == [] and told["sites"][SITE]["state"] == "fills"  # its window asks for no file store: it fetches none
    assert paths(one, "reads") == whole("1", "2") and state(one) == "read"  # and when Noir reads through it again, it reads


# ------------------------------------------------------------ the helper as shipped


def test_the_helpers_identity_is_the_one_the_small_program_answers_to():
    manifest = json.loads((HELPER / "manifest.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(base64.b64decode(manifest["key"])).hexdigest()[:32]
    assert "".join(chr(ord("a") + int(digit, 16)) for digit in digest) == EXTENSION_ID and ORIGIN == f"chrome-extension://{EXTENSION_ID}/"
    assert manifest["version"] == SHIPPED and manifest["manifest_version"] == 3


def test_the_helper_asks_the_browser_for_no_more_than_it_needs():
    manifest = json.loads((HELPER / "manifest.json").read_text(encoding="utf-8"))
    assert sorted(manifest["permissions"]) == ["activeTab", "alarms", "nativeMessaging", "scripting", "storage"]  # scripting: to put an answer in a hand-in page of a site the user let it into
    assert len(manifest["description"]) <= 132  # a browser shows no more of it
    assert manifest["optional_host_permissions"] == ["https://*/*"] and "host_permissions" not in manifest  # no site until the user allows one, in the browser's own question
    assert "content_scripts" not in manifest and "externally_connectable" not in manifest and "web_accessible_resources" not in manifest
    assert sorted(path.name for path in HELPER.iterdir()) == ["background.js", "manifest.json", "popup.css", "popup.html", "popup.js"]


def test_the_helpers_scripts_post_nothing_press_nothing_and_run_nothing_they_were_handed():
    background, popup = (HELPER / "background.js").read_text(encoding="utf-8"), (HELPER / "popup.js").read_text(encoding="utf-8")
    code = "\n".join(line for line in background.splitlines() if not line.lstrip().startswith("//"))
    assert set(re.findall(r'method: "(\w+)"', code)) == {"GET"} and code.count("fetch(") == 2
    # One tab, the hand-in page, and two scripts of its own in it: the one that puts the answer in the box, and the one that says so.
    assert code.count("chrome.tabs.create(") == 1 and code.count("chrome.tabs.") == 2 and set(re.findall(r"func: (\w+)", code)) == {"putIn", "strip"} and code.count("executeScript(") == 2
    script = code[code.index("function putIn("):code.index("function strip(")]
    for never in (".click(", ".submit(", "requestSubmit", "submit_assignment", "KeyboardEvent", "fetch(", "cookie", "localStorage", "postMessage"):
        assert never not in script, never  # it presses nothing, sends nothing, and reads nothing of the page but its headings and its box
    assert ".click(" not in code and "requestSubmit" not in code and "innerHTML =" not in code
    for never in ("chrome.cookies", "chrome.webRequest", "chrome.downloads", "eval(", "new Function", "importScripts", "XMLHttpRequest", "sendBeacon", "WebSocket", "document.cookie"):
        assert never not in code, never
    assert f'const HOST = "{HOST_NAME}"' in code and code.count("connectNative(") == 1
    assert "fetch(" not in popup and "innerHTML" not in popup and "chrome.tabs.create" not in popup and "chrome.tabs.update" not in popup
    assert popup.count("chrome.permissions.request(") == 1  # asked only on the user's press, by the browser itself
    page = (HELPER / "popup.html").read_text(encoding="utf-8")
    assert "http" not in page.replace("https://", "").replace("http-equiv", "") and "<script src=\"popup.js\">" in page and page.count("<script") == 1  # nothing fetched from anywhere


# ------------------------------------------------------------ the small program


def framed(*messages):
    return io.BytesIO(b"".join(struct.pack("<I", len(body)) + body for body in (json.dumps(message).encode("utf-8") for message in messages)))


def said(stream):
    out, raw = [], stream.getvalue()
    while raw:
        (size,) = struct.unpack("<I", raw[:4])
        out.append(json.loads(raw[4:4 + size]))
        raw = raw[4 + size:]
    return out


def course(ident, name="Introductory Biology"):
    return {"id": ident, "name": name, "groups": [], "modules": []}


def test_the_program_answers_only_noirs_own_helper(tmp_path):
    for argv in ([str(tmp_path)], [str(tmp_path), "chrome-extension://someoneelse/"], [str(tmp_path), ORIGIN.rstrip("/")], [ORIGIN, str(tmp_path)]):
        out = io.BytesIO()
        assert hosting.main(argv, framed({"type": "hello", "version": "0.2.0", "sites": []}), out) == 2
        assert out.getvalue() == b"" and list(tmp_path.iterdir()) == []


def test_hello_is_written_down_and_answered_with_noirs_orders(tmp_path):
    (tmp_path / "orders.json").write_text(json.dumps({"read": 3, "files": [{"site": SITE, "course": "1", "file": "5"}, {"site": SITE, "course": "../1", "file": "5"}, {"site": "http://plain.test", "course": "1", "file": "5"},
                                                                          {"site": SITE, "course": "1", "file": "6", "url": "https://elsewhere.test/x"}]}), encoding="utf-8")
    out = io.BytesIO()
    assert hosting.main([str(tmp_path), ORIGIN, "--parent-window=0"], framed({"type": "hello", "version": "0.2.0", "paused": False, "sites": [{"site": SITE, "kind": "canvas", "state": "read", "at": "x", "why": ""},
                                                                                                                          {"site": "not a site", "state": "read"}]}), out) == 0
    status = json.loads((tmp_path / "status.json").read_text(encoding="utf-8"))
    assert status["version"] == "0.2.0" and [one["site"] for one in status["sites"]] == [SITE] and status["seen"]
    (orders,) = said(out)
    # Numbers and the site's own address only: an order with anything else in it is left out, and an address in one is never passed on.
    assert orders == {"type": "orders", "read": 3, "files": [{"site": SITE, "course": "1", "file": "5"}, {"site": SITE, "course": "1", "file": "6"}]}


def test_a_reading_is_kept_whole_and_a_course_not_read_this_time_keeps_what_was_read_before(tmp_path):
    sent = []
    host = Host(tmp_path, sent.append, clock=lambda: "2026-12-23T09:00:00Z")
    host.hear({"type": "hello", "version": "0.2.0", "sites": []})
    host.hear({"type": "course", "site": SITE, "course": course("1")})
    host.hear({"type": "course", "site": SITE, "course": course("2", "Calculus II")})
    where = tmp_path / "sites" / site_dir(SITE) / "read.json"
    assert not where.exists()  # nothing is in place until the reading is whole
    host.hear({"type": "read", "site": SITE, "kind": "canvas", "listed": ["1", "2"], "report": [{"list": "courses", "count": 2}]})
    first = json.loads(where.read_text(encoding="utf-8"))
    assert [one["name"] for one in first["courses"]] == ["Introductory Biology", "Calculus II"] and first["site"] == SITE and first["kind"] == "canvas" and first["helper"] == "0.2.0"
    assert sent[-1] == {"type": "kept", "site": SITE, "courses": 2}
    host.clock = lambda: "2026-12-23T09:30:00Z"
    host.hear({"type": "course", "site": SITE, "course": course("1", "Biology, renamed")})
    host.hear({"type": "read", "site": SITE, "kind": "canvas", "listed": ["1", "2", "3"]})
    again = json.loads(where.read_text(encoding="utf-8"))
    assert [(one["name"], one.get("stale", False), one["read"]) for one in again["courses"]] == [("Biology, renamed", False, "2026-12-23T09:30:00Z"), ("Calculus II", True, "2026-12-23T09:00:00Z")]
    host.hear({"type": "read", "site": SITE, "kind": "canvas", "listed": ["1"]})  # a course the site no longer lists goes
    assert [one["id"] for one in json.loads(where.read_text(encoding="utf-8"))["courses"]] == ["1"]


def test_what_is_not_as_it_should_be_is_passed_over(tmp_path):
    sent = []
    host = Host(tmp_path, sent.append)
    for message in (None, [], "read", {"type": "course", "site": "file:///c:/x", "course": course("1")}, {"type": "course", "site": SITE, "course": {"id": "../1"}}, {"type": "course", "site": SITE, "course": "words"},
                    {"type": "read", "site": SITE, "kind": "something else"}, {"type": "read", "site": SITE + "/../../x", "kind": "canvas"},
                    {"type": "file", "site": SITE, "course": "..", "file": "5", "name": "x", "data": "QQ=="}, {"type": "file", "site": SITE, "course": "1", "file": "5/../..", "name": "x", "data": "QQ=="},
                    {"type": "file", "site": SITE, "course": "1", "file": "5", "name": "x", "data": "not base64!"}, {"type": "run", "command": "calc"}):
        host.hear(message)
    assert sent == [] and not (tmp_path / "sites").exists()


def test_a_file_is_kept_under_a_safe_name_inside_its_sites_own_folder(tmp_path):
    sent = []
    host = Host(tmp_path, sent.append, clock=lambda: "2026-12-23T09:00:00Z")
    host.hear({"type": "file", "site": SITE, "course": "1", "file": "5", "name": "..\\..\\..\\Startup\\run.bat", "mime": "application/pdf", "data": base64.b64encode(b"%PDF-made").decode()})
    base = tmp_path / "sites" / site_dir(SITE)
    index = json.loads((base / "files.json").read_text(encoding="utf-8"))
    kept = index["1/5"]
    assert kept["path"].startswith("files/1/5-") and kept["path"].count("/") == 2  # its own name can't take it out of its folder
    files = [path for path in tmp_path.rglob("*") if path.is_file()]
    assert sorted(path.name for path in files) == sorted(["files.json", Path(kept["path"]).name])
    (the_file,) = [path for path in files if path.name != "files.json"]
    assert the_file.parent == base / "files" / "1" and the_file.read_bytes() == b"%PDF-made" and "\\" not in the_file.name and "/" not in the_file.name
    assert kept["size"] == 9 and kept["got"] == "2026-12-23T09:00:00Z" and sent[-1] == {"type": "kept", "site": SITE, "file": "5"}
    host.hear({"type": "file", "site": SITE, "course": "1", "file": "6", "failed": "The file is locked for now."})
    host.hear({"type": "file", "site": SITE, "course": "1", "file": "7", "name": "empty.pdf", "data": ""})
    index = json.loads((base / "files.json").read_text(encoding="utf-8"))
    assert index["1/6"] == {"failed": "The file is locked for now.", "when": "2026-12-23T09:00:00Z"} and index["1/7"]["failed"] == "It came with nothing in it."
    # What was fetched, or couldn't be, is ordered no more.
    (tmp_path / "orders.json").write_text(json.dumps({"read": 0, "files": [{"site": SITE, "course": "1", "file": number} for number in ("5", "6", "8")]}), encoding="utf-8")
    assert host.orders()["files"] == [{"site": SITE, "course": "1", "file": "8"}]


def test_orders_are_told_again_only_when_they_change(tmp_path):
    sent = []
    host = Host(tmp_path, sent.append)
    host.tell_orders()
    host.tell_orders()
    assert sent == [{"type": "orders", "read": 0, "files": []}]
    (tmp_path / "orders.json").write_text(json.dumps({"read": 1, "files": []}), encoding="utf-8")
    host.tell_orders()
    assert sent[-1] == {"type": "orders", "read": 1, "files": []} and len(sent) == 2
    (tmp_path / "orders.json").write_text("{ not json", encoding="utf-8")
    host.tell_orders()
    assert sent[-1] == {"type": "orders", "read": 0, "files": []}  # an orders file that can't be read orders nothing


# ------------------------------------------------------------ Noir's side


def helper(tmp_path, now=NOW, here=True):
    return Helper(tmp_path / "school", registry=MemoryRegistry(), now=lambda: now, here=here, python="C:\\made up\\python.exe")


def test_setting_up_names_the_program_to_the_browsers_for_the_helper_alone_and_removing_takes_it_back(tmp_path):
    mine = helper(tmp_path)
    assert not mine.is_set_up() and mine.status()["set_up"] is False
    assert mine.set_up() == {"ok": True} and mine.is_set_up() and mine.set_up() == {"ok": True}
    manifest = json.loads((mine.folder / "host.json").read_text(encoding="utf-8"))
    assert manifest["name"] == HOST_NAME and manifest["type"] == "stdio" and manifest["allowed_origins"] == [ORIGIN]  # the browser starts it for this helper and no other
    starter = Path(manifest["path"]).read_text(encoding="utf-8")
    assert '"C:\\made up\\python.exe" -m concierge.browser.host' in starter and f'"{mine.folder}" %*' in starter
    named = {key: mine._registry.get(f"{key}\\{HOST_NAME}") for _, key in browser.BROWSERS}
    assert len(named) == 3 and set(named.values()) == {str(mine.folder / "host.json")}
    (mine.folder / "sites" / "x").mkdir(parents=True)
    (mine.folder / "sites" / "x" / "read.json").write_text("{}", encoding="utf-8")
    (mine.folder / "sites" / "x" / "kept.pdf").write_text("a fetched file", encoding="utf-8")
    mine.remove()
    assert not mine.is_set_up() and all(mine._registry.get(f"{key}\\{HOST_NAME}") == "" for _, key in browser.BROWSERS)
    assert not (mine.folder / "host.json").exists() and not (mine.folder / "sites" / "x" / "read.json").exists()
    assert (mine.folder / "sites" / "x" / "kept.pdf").exists()  # what was fetched is the user's material, and stays


def test_on_another_system_nothing_is_set_up_and_it_says_so(tmp_path):
    mine = helper(tmp_path, here=False)
    assert mine.set_up() == {"ok": False, "why": browser.NOT_HERE_YET} and not mine.folder.exists() and mine.status()["here"] is False


def test_whether_the_helper_is_there_is_its_own_last_word_and_each_site_is_said_in_plain_words(tmp_path):
    mine = helper(tmp_path)
    mine.set_up()
    assert mine.status()["there"] is False and mine.status()["sites"] == [] and mine.status()["folder"] == str(extension_dir())
    stamp = lambda when: when.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    (mine.folder / "status.json").write_text(json.dumps({"seen": stamp(NOW - timedelta(seconds=30)), "version": "0.1.0", "paused": True, "sites": [
        {"site": SITE, "kind": "canvas", "state": "signed_out", "at": "x", "why": ""}, {"site": "https://b.test", "state": "made up"}, "words"]}), encoding="utf-8")
    told = mine.status()
    assert told["there"] is True and told["old"] is True and told["paused"] is True
    assert told["sites"][0] == {"host": "canvas.school.test", "kind": "canvas", "state": "signed_out", "says": STATES["signed_out"], "at": "x", "why": ""}
    assert told["sites"][1]["state"] == "waiting"  # a word Noir doesn't know is never shown
    (mine.folder / "status.json").write_text(json.dumps({"seen": stamp(NOW - timedelta(minutes=5)), "version": SHIPPED, "sites": []}), encoding="utf-8")
    assert mine.status()["there"] is False and mine.status()["old"] is False
    (mine.folder / "status.json").write_text("[1, 2", encoding="utf-8")
    assert mine.status()["there"] is False


def test_noir_asks_by_numbers_and_never_twice_for_what_it_has(tmp_path):
    mine = helper(tmp_path)
    mine.want(read=True)
    mine.want(read=True, files=[{"site": SITE, "course": "1", "file": "5"}, {"site": SITE, "course": "1", "file": "5"}, {"site": SITE, "course": "one", "file": "5"}])
    asked_ = json.loads((mine.folder / "orders.json").read_text(encoding="utf-8"))
    assert asked_["read"] == int(NOW.timestamp()) + 1 and asked_["files"] == [{"site": SITE, "course": "1", "file": "5"}]
    base = mine.folder / "sites" / site_dir(SITE)
    base.mkdir(parents=True)
    (base / "files.json").write_text(json.dumps({"1/5": {"failed": "The file is locked for now.", "when": "x"}}), encoding="utf-8")
    mine.want()
    assert json.loads((mine.folder / "orders.json").read_text(encoding="utf-8"))["files"] == []
    mine.again(SITE, "1", "5")  # the user's own "try again"
    assert json.loads((mine.folder / "orders.json").read_text(encoding="utf-8"))["files"] == [{"site": SITE, "course": "1", "file": "5"}]
    assert json.loads((base / "files.json").read_text(encoding="utf-8")) == {}


def test_what_was_handed_over_is_the_newest_reading_with_only_files_inside_its_own_folder(tmp_path):
    mine = helper(tmp_path)
    assert mine.handed("canvas") == (None, {}) and mine.changed() == ()
    sent = []
    host = Host(mine.folder, sent.append, clock=lambda: "2026-12-23T09:00:00Z")
    host.hear({"type": "course", "site": SITE, "course": course("1")})
    host.hear({"type": "read", "site": SITE, "kind": "canvas", "listed": ["1"]})
    host.hear({"type": "file", "site": SITE, "course": "1", "file": "5", "name": "Lab 3 handout.pdf", "data": base64.b64encode(b"%PDF-made").decode()})
    before = mine.changed()
    reading, files = mine.handed("canvas")
    assert reading["site"] == SITE and [one["id"] for one in reading["courses"]] == ["1"]
    assert Path(files["1/5"]["path"]).read_bytes() == b"%PDF-made" and mine.handed("something else") == (None, {})
    # An index changed by hand can't name a file outside the site's own folder.
    base = mine.folder / "sites" / site_dir(SITE)
    outside = tmp_path / "outside.txt"
    outside.write_text("not the helper's", encoding="utf-8")
    index = json.loads((base / "files.json").read_text(encoding="utf-8"))
    index["1/6"] = {"name": "x", "path": "../../../outside.txt"}
    index["1/7"] = {"name": "y", "path": str(outside)}
    index["1/8"] = {"failed": "The file is locked for now.", "when": "x"}
    (base / "files.json").write_text(json.dumps(index), encoding="utf-8")
    _, files = mine.handed("canvas")
    assert set(files) == {"1/5", "1/8"} and mine.changed() != before


# ---------------------------------------------------------------- terms (23 December 2026)


def test_only_the_courses_of_now_are_read_whole_and_the_ones_that_are_over_are_handed_on_by_name_term_and_grade(played):
    one = played["terms"]
    paths = [re.sub(r"\?.*", "", row["url"].replace(SITE, "")) for row in asked(one)]
    # This term's course (1) and the one of a term to come (8) are read whole. The work of the course of a term long over (5),
    # though the site still lists it as open, and of the seminar whose own dates are gone by (9), is never asked for.
    assert paths == whole("1", "8")
    sent = [row["course"]["id"] for row in handed(one, "course")]
    courses = {row["course"]["id"]: row["course"] for row in handed(one, "course")}
    assert sorted(sent) == ["1", "5", "6", "8", "9"]  # the one both lists name is handed on once
    for over in ("5", "6", "9"):
        assert courses[over]["skipped"] == "past" and courses[over]["groups"] == [] and courses[over]["modules"] == [] and courses[over]["syllabus"] == ""
    assert "skipped" not in courses["1"] and "skipped" not in courses["8"] and courses["1"]["groups"] and courses["1"]["syllabus"]
    assert courses["5"]["term"] == "Spring 2026" and courses["5"]["term_start"] == SPRING["start_at"] and courses["5"]["term_end"] == SPRING["end_at"]
    assert courses["5"]["enrollments"][0]["computed_final_score"] == 85.0 and courses["5"]["enrollments"][0]["computed_final_grade"] == "B"
    assert courses["6"]["enrollments"][0]["computed_final_score"] == 91.0 and courses["6"]["code"] == "PHYS 151"
    assert courses["9"]["term"] == "Default Term" and courses["9"]["term_end"] == "" and courses["9"]["end"] == "2026-08-20T07:00:00Z"
    assert courses["1"]["hides_total"] is True and courses["1"]["term_start"] == FALL["start_at"] and courses["8"]["term"] == "Winter 2027"
    assert sorted(handed(one, "read")[0]["listed"]) == ["1", "5", "6", "8", "9"] and state(one) == "read"
    assert "An old syllabus" not in json.dumps(one["toNoir"])


def test_between_two_terms_the_one_just_over_is_still_read_whole(played):
    one = played["between terms"]  # the fall term ended four days ago and nothing newer has begun: it is still the one that is now
    paths = [re.sub(r"\?.*", "", row["url"].replace(SITE, "")) for row in asked(one)]
    assert paths == whole("1")
    courses = {row["course"]["id"]: row["course"] for row in handed(one, "course")}
    assert "skipped" not in courses["1"] and courses["5"]["skipped"] == "past"


def test_a_site_that_will_not_list_the_courses_that_are_over_is_still_read(played):
    one = played["finished refused"]
    assert state(one) == "read" and [row["course"]["id"] for row in handed(one, "course")] == ["1", "2"] and len(asked(one)) == len(whole("1", "2"))
    assert {"list": "finished", "how": "refused", "count": 0} in handed(one, "read")[0]["report"]


def test_a_check_for_a_person_at_the_list_of_finished_courses_stops_the_helper_like_any_other(played):
    one = played["finished asks for a person"]
    assert state(one) == "stopped" and one["kept"]["sites"][SITE]["why"] == "It asked to prove a person is there."
    paths = [re.sub(r"\?.*", "", row["url"].replace(SITE, "")) for row in asked(one)]
    assert paths == ["/api/v1/users/self", "/api/v1/courses", "/api/v1/courses"]  # nothing more is asked once the site asks for a person
    assert not handed(one, "course") and not handed(one, "read")


def test_a_course_that_ended_lately_is_still_read_whole_since_its_last_grades_are_posted_then(played):
    one = played["ended lately"]
    paths = [re.sub(r"\?.*", "", row["url"].replace(SITE, "")) for row in asked(one)]
    assert paths == whole("1", "7")  # the open course, and the one the site calls over since three days ago; nothing of the ones over since spring
    courses = {row["course"]["id"]: row["course"] for row in handed(one, "course")}
    ended = courses["7"]
    assert ended["over"] is True and "skipped" not in ended and ended["syllabus"] == "<p>Exams 60%, homework 40%.</p>" and ended["groups"] and ended["tabs"] == [{"id": "home", "label": "Home", "type": "internal", "html_url": "/courses/1", "hidden": False}]
    assert ended["enrollments"][0]["computed_final_score"] == 98.9 and ended["term_end"] == "2026-12-20T08:00:00Z"
    assert "over" not in courses["1"] and courses["6"]["skipped"] == "past" and courses["6"]["syllabus"] == "" and "over" not in courses["6"]
    assert sorted(handed(one, "read")[0]["listed"]) == ["1", "5", "6", "7"] and state(one) == "read"


def test_a_reading_ends_at_a_courses_menu_or_pages_as_at_any_list(played):
    out = played["signed out at the menu"]
    paths = [re.sub(r"\?.*", "", row["url"].replace(SITE, "")) for row in asked(out)]
    assert paths == whole("1")[:-1] and state(out) == "signed_out" and not handed(out, "course") and not handed(out, "read")  # nothing more is asked, and nothing is said to be read
    person = played["a person at the pages"]
    paths = [re.sub(r"\?.*", "", row["url"].replace(SITE, "")) for row in asked(person)]
    assert paths == whole("1") and state(person) == "stopped" and person["kept"]["sites"][SITE]["why"] == "It asked to prove a person is there." and not handed(person, "course")


def test_a_course_that_ended_lately_and_is_shut_to_the_student_is_not_read_whole(played):
    one = played["ended and shut"]
    paths = [re.sub(r"\?.*", "", row["url"].replace(SITE, "")) for row in asked(one)]
    courses = {row["course"]["id"]: row["course"] for row in handed(one, "course")}
    assert paths == whole("1") and list(courses) == ["1"]  # nothing is handed over in place of what was read of it before
    assert handed(one, "read")[0]["listed"] == ["1", "7"]


# ------------------------------------------------------------ what the student typed there, only after their yes (25 December 2026)


def typed_in(rows):
    return {one["name"]: (one["submission"] or {}).get("typed") for row in rows for group in row["course"]["groups"] for one in group["assignments"]}


def test_what_the_student_typed_is_handed_on_only_where_noir_says_they_agreed_and_nothing_more_is_asked_of_the_site(played):
    said = typed_in(handed(played["typed"], "course"))
    assert said["Reading response 1"] == ["<p>I don't buy it.</p>"]
    assert said["Discussion 3"] == ["<p>I take the 44.</p>", *(f"<p>Reply {n}</p>" for n in range(4))]  # their own posts alone, and no more than a few
    assert said["Quiz 6"] is None and said["Lab report 3"] is None and said["Essay 2"] is None  # a quiz's answers never, nor a word kept beside a file
    assert said["Discussion 4"] is None  # whose the posts are isn't said: none is handed on
    assert len(said["Essay 1"][0]) == 40_000
    one = played["typed and not agreed"]
    assert set(typed_in([row for row in one["toNoir"][:next(at for at, row in enumerate(one["toNoir"]) if "mark" in row)] if row.get("type") == "course"]).values()) == {None}
    agreed = one["toNoir"][next(at for at, row in enumerate(one["toNoir"]) if row.get("mark") == "agreed"):next(at for at, row in enumerate(one["toNoir"]) if row.get("mark") == "taken back")]
    assert typed_in([row for row in agreed if row.get("type") == "course"])["Reading response 1"] == ["<p>I don't buy it.</p>"]
    assert set(typed_in(handed(one, "course", "taken back")).values()) == {None}  # only true is a yes
    first = [row["url"] for row in played["typed"]["asked"]]
    assert first == [row["url"] for row in one["asked"][:len(first)]] and all(MAY_ASK.match(url) for url in first)  # the very same questions either way


def test_the_word_that_typed_text_may_be_handed_on_goes_with_noirs_orders_and_outlasts_them(tmp_path):
    mine, said = helper(tmp_path), []
    host = Host(mine.folder, said.append)
    assert "typed" not in host.orders()
    mine.let_typed(False)
    assert not (mine.folder / "orders.json").exists()  # nothing to take back, so nothing is written
    mine.let_typed(True)
    mine.want(read=True, files=[{"site": SITE, "course": "1", "file": "5"}])
    assert host.orders() == {"type": "orders", "read": int(NOW.timestamp()), "files": [{"site": SITE, "course": "1", "file": "5"}], "typed": True}
    mine.let_typed(False)
    assert host.orders() == {"type": "orders", "read": int(NOW.timestamp()), "files": [{"site": SITE, "course": "1", "file": "5"}]}
