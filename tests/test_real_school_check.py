"""The real-school check (evals/school/real-school-check): a small helper for the user's own browser that reads a few of
their school site's own data addresses once and writes a report of shapes: counts, statuses, milliseconds, the names of
fields and a few fixed words. Never a name, a text, a score, a date, an id or an address of anything it read.

Nobody can load the helper in a browser before the user does, so what can be held without one is held here. Its probe is
played with Node by tests/real_school_check.js against a made-up Canvas, Gradescope and Panopto in which everything a
report must not hold carries a marker, and its background script against a stand-in for the browser; where Node isn't
installed those tests are skipped, and the ones that read the helper's files still run."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

NODE = shutil.which("node")
PLAY = Path(__file__).with_name("real_school_check.js")
CHECK = Path(__file__).parents[1] / "evals" / "school" / "real-school-check"
HELPER = Path(os.environ.get("NOIR_CHECK") or CHECK / "helper")  # NOIR_CHECK names another copy of the helper, for planting a fault in it
FILES = {"manifest.json", "popup.html", "popup.css", "popup.js", "probe.js", "background.js"}
SCRIPTS = ("popup.js", "probe.js", "background.js")
NOT_SIGNED_IN, READ = "not signed in", "read"
NOT_ONE = "nothing read: not one of the three sites"
STRING_IDS = "application/json+canvas-string-ids, application/json"  # how Canvas's own pages ask, so that an id comes as text
JARGON = re.compile(r"\b(?:API|APIs|JSON|LMS|endpoint|endpoints)\b", re.IGNORECASE)
UNMARKED_NUMBERS = {"allowed_attempts", "group_weight"}  # the made-up numbers a shape is worked out from, so they can't carry a marker
BUCKETS = {"0": 0, "1-200": 0, "200-2k": 0, "2k-20k": 0, "20k+": 0}
# What the probe may ask, and nothing else: each site's short, fixed list.
MAY_ASK = {
    "canvas": [r"/api/v1/users/self",
               r"/api/v1/courses\?enrollment_state=(?:active|completed)&include\[\]=term&include\[\]=total_scores&include\[\]=syllabus_body&include\[\]=grading_scheme&per_page=50",
               r"/api/v1/courses/\d+/assignment_groups\?include\[\]=assignments&include\[\]=submission&per_page=50", r"/api/v1/courses/\d+/grading_standards",
               r"/api/v1/courses/\d+/modules\?include\[\]=items&per_page=50", r"/api/v1/courses/\d+/tabs", r"/api/v1/courses/\d+/pages\?include\[\]=body&per_page=50",
               r"/api/v1/courses/\d+/(?:files|quizzes)\?per_page=50",
               r"/api/v1/announcements\?(?:context_codes\[\]=course_\d+&){1,2}start_date=\d{4}-\d\d-\d\d&end_date=\d{4}-\d\d-\d\d&per_page=50",
               r"/api/v1/planner/items\?start_date=\d{4}-\d\d-\d\d&end_date=\d{4}-\d\d-\d\d&per_page=50"],
    "gradescope": [r"/account", r"/courses/\d+"],
    "panopto": [r"/Panopto/api/v1/users/me/sessions/viewed", r"/Panopto/api/v1/folders/[0-9a-f-]{36}/sessions", r"/Panopto/Pages/Transcription/GenerateSRT\.ashx\?id=[0-9a-f-]{36}&language=0"],
}


@pytest.fixture(scope="module")
def played():
    if not NODE:
        pytest.skip("the probe is played with Node, which isn't installed here")
    done = subprocess.run([NODE, str(PLAY)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def leaves(value, key=""):
    """Every string, number and key in a piece of JSON, each with the key it stands under."""
    if isinstance(value, dict):
        for name, inner in value.items():
            yield "key", name, key
            yield from leaves(inner, name)
    elif isinstance(value, list):
        for inner in value:
            yield from leaves(inner, key)
    elif isinstance(value, bool) or value is None:
        return
    elif isinstance(value, str):
        yield "string", value, key
    else:
        yield "number", value, key


def one(played, name):
    return played["scenarios"][name]


def read(name):
    return (HELPER / name).read_text(encoding="utf-8")


# ------------------------------------------------------------ (1) a report holds shapes, never content


def test_everything_made_up_that_must_stay_out_carries_a_marker(played):
    """The ground the next tests stand on: in the made-up answers every free string has SECRET in it, and every id, score
    and other number 777. The only values without one are words on the probe's own lists and the types of files, from
    which a shape is worked out."""
    lists = played["lists"]
    words = {word for group in lists["LISTS"].values() for word in group} | set(lists["FILE_KINDS"]) | set(played["plain"])
    seen = 0
    for kind, value, key in leaves(played["answers"]):
        if kind == "string":
            assert "secret" in value.lower() or "777" in value or value in words or value == "", (key, value)
        elif kind == "number":
            assert "777" in json.dumps(value) or key in UNMARKED_NUMBERS, (key, value)
        seen += 1
    assert seen > 900  # the made-up sites are not small


def test_nothing_that_was_read_is_in_any_report(played):
    assert len(played["scenarios"]) >= 30
    for name, got in played["scenarios"].items():
        text = json.dumps([got["report"], got["lines"], got["file"]]).lower()
        assert "secret" not in text, name
        assert "777" not in text, name
        for host in played["hosts"]:
            assert host not in text, (name, host)
        assert "://" not in text and "http" not in text and "www." not in text and "@" not in text, name
        assert not re.search(r"\d{4}-\d\d", text), name  # no date, the check's own day included
        told = {value for kind, value, _ in leaves(got["report"]) if kind != "number"}
        assert not told & set(played["plain"]), name  # a file's type is turned into a kind, and is not written down
    # What the background script says of its one answer is no different: how the answer looked, and not a word of it.
    worker = played["worker"]
    said = [worker[name]["told"] for name in ("stayed", "closed", "fixed", "unallowed", "plain", "more")] + [got["told"] for got in worker["answers"].values()]
    assert len(said) == 10
    for told in said:
        assert all(isinstance(value, (bool, int)) or (key == "why" and value in ("not allowed for this site", "not a secure site's address")) for key, value in told.items()), told


def test_a_report_is_made_only_of_counts_and_the_probes_own_words(played):
    """Whatever the answers held, a report's every value is a whole number or one of the probe's fixed words, an address is a
    pattern of the sites' own words, and a key is a field's name or a word of a list."""
    lists = played["lists"]
    words = set(lists["VOCABULARY"])
    parts = "|".join(re.escape(word) for word in lists["PATH_WORDS"])
    address = re.compile(rf"(?:/(?:{parts}|:id))+")
    field = re.compile(lists["FIELD"])
    listed = {word for group in (lists["BUCKETS"], lists["FILE_KINDS"], lists["ATTEMPTS"], lists["STATUS_KINDS"], lists["TOOL_KINDS"], lists["STANDINGS"], lists["STAMP_KINDS"], [lists["OTHER"]])
              for word in group}
    for name, got in played["scenarios"].items():
        for kind, value, key in leaves(got["report"]):
            if kind == "number":
                assert isinstance(value, int) and 0 <= value < 100000, (name, key, value)
            elif kind == "string":
                assert value in words or address.fullmatch(value), (name, key, value)
            else:
                assert field.fullmatch(value) or value in listed, (name, value)
        assert got["report"]["outcome"] in lists["OUTCOMES"], name


def test_a_field_is_named_only_when_its_name_looks_like_a_programs(played):
    pure = played["pure"]
    assert pure["fields"] == {"id": 2, "name": 1, "y" * 40: 1, "(other)": 4}  # with a space, a hyphen, a digit first, or 41 letters: counted, unnamed
    assert pure["fieldsProto"] == {"constructor": 1, "toString": 1, "(other)": 1}
    assert played["lists"]["FIELD"] == "^[A-Za-z_][A-Za-z0-9_]{0,39}$"
    assert one(played, "canvas")["report"]["canvas"]["self"]["fields"]["(other)"] == 3


def test_lengths_are_buckets_and_words_come_only_from_the_lists(played):
    pure = played["pure"]
    assert pure["buckets"] == ["0", "1-200", "1-200", "200-2k", "200-2k", "2k-20k", "2k-20k", "20k+", "0"]
    assert pure["lengths"] == {"0": 3, "1-200": 1, "200-2k": 1, "2k-20k": 0, "20k+": 1}
    assert pure["tally"] == {"online_upload": 2, "none": 1, "other": 4}  # a word in other letters is not the word
    assert pure["files"] == ["pdf", "document", "document", "slides", "slides", "sheet", "sheet", "image", "video", "audio", "document", "document", "slides", "sheet", "other", "other"]
    assert pure["statuses"] == ["no submission", "no submission", "submitted", "submitted", "a score", "graded", "submitted", "late", "late", "other", "other", "other"]
    assert pure["captions"] == ["srt", "vtt", "vtt", "a web page", "other", "other", "a web page"]
    lists = played["lists"]["LISTS"]
    assert lists["tab_ids"] == ["home", "syllabus", "modules", "assignments", "grades", "files", "pages", "announcements", "discussions", "quizzes", "people"]
    assert {"online_text_entry", "online_upload", "online_quiz", "external_tool", "on_paper", "none"} <= set(lists["submission_types"])
    assert lists["item_types"] == ["File", "Page", "Discussion", "Assignment", "Quiz", "SubHeader", "ExternalUrl", "ExternalTool"]
    assert set(lists["grading_types"]) == {"pass_fail", "percent", "letter_grade", "gpa_scale", "points", "not_graded"}
    assert played["lists"]["FILE_KINDS"] == ["pdf", "document", "slides", "sheet", "image", "video", "audio", "other"]
    assert lists["roles"] == ["student", "teacher", "ta", "observer", "designer"]
    assert set(lists) == {"submission_types", "item_types", "workflow_states", "plannable_types", "grading_types", "tab_ids", "roles", "refusals"}


def test_an_address_is_written_as_a_pattern(played):
    assert played["pure"]["patterns"] == ["/api/v1/courses/:id/modules", "/api/v1/courses/:id/files/:id", "/courses/:id/:id", "/Panopto/Pages/Transcription/GenerateSRT.ashx",
                                          "/Panopto/api/v1/folders/:id/sessions", "/", "/api/v1/users/self"]
    asked = [entry["address"] for entry in one(played, "canvas")["report"]["requests"]]
    assert asked[:3] == ["/api/v1/users/self", "/api/v1/courses", "/api/v1/courses/:id/assignment_groups"]
    assert asked[-2:] == ["/api/v1/announcements", "/api/v1/planner/items"]


def test_an_outside_site_is_a_kind_and_never_its_host(played):
    lists, tools = played["lists"], played["pure"]["tools"]
    kinds = [kind for kind, ends in lists["TOOL_HOSTS"].items() for _ in ends]
    assert tools["everyHost"] == kinds and tools["bareHost"] == kinds
    assert lists["TOOL_KINDS"] == ["gradescope", "panopto", "google", "youtube", "zoom", "piazza", "ed discussion", "pearson", "mcgraw hill", "cengage", "wiley", "zybooks", "turnitin",
                                   "perusall", "kaltura", "top hat", "iclicker", "other"]
    assert tools["lookalike"] == ["other", "other", "other"]  # a name that only looks like one, or has one in it somewhere, is not one
    assert tools["byLabel"] == ["gradescope", "panopto", "zoom", "ed discussion", "top hat", "pearson", "other", "other"]
    assert tools["hostBeatsLabel"] == "youtube" and tools["notAnAddress"] == "other"


def test_a_title_never_decides_what_a_link_is(played):
    """A course's menu gives a tool no address, so there a whole word of its label has to do. Anywhere else the address
    decides alone: "Zoom in on the campus map" was once counted as Zoom, and "Mastering APA citations" as Pearson."""
    lists, tools = played["lists"], played["pure"]["tools"]
    assert tools["titleOfALink"] == ["other"] * 4  # a link with an address of its own, on no list
    assert tools["insideAWord"] == ["other"] * 5  # with no address: only a whole word counts
    assert "mastering" not in {word for words in lists["TOOL_WORDS"].values() for word in words}
    first = one(played, "canvas")["report"]["canvas"]["course"][0]
    assert first["modules"]["outside_links"] == {"google": 1, "youtube": 1, "other": 1}  # the "other" is a blog whose title says Zoom and mastering
    # A menu tool gets its kind from the address the same tool has among the course's assignments and modules, where
    # there is one; from a whole word of its label failing that; and the report says how many were told each way.
    assert first["tabs"]["outside_tools"] == {"count": 4, "kinds": {"gradescope": 1, "panopto": 1, "piazza": 1, "other": 1}, "told_by": {"address": 2, "label": 1, "neither": 1}}


# ------------------------------------------------------------ (2) every question is a GET to this very site


def test_every_question_is_a_get_to_a_relative_address_with_the_pages_own_sign_in(played):
    total = 0
    for name, got in played["scenarios"].items():
        site = got["report"]["site"]
        for asked in got["asked"]:
            where = asked["address"]
            assert asked["method"] == "GET" and asked["body"] is False, (name, asked)
            assert where.startswith("/") and not where.startswith("//") and "\\" not in where and "://" not in where and ".." not in where, (name, where)
            assert asked["credentials"] == "same-origin" and asked["mode"] == "same-origin", (name, asked)  # the sign-in goes nowhere else, and neither does a redirect
            assert asked["headers"] == ["Accept"], (name, asked)
            assert (asked["accept"] == STRING_IDS) == (site == "canvas"), (name, asked)
            assert any(re.fullmatch(shape, where) for shape in MAY_ASK[site]), (name, where)
            total += 1
        assert got["most"] <= 1, name  # one at a time
        assert len(got["asked"]) <= played["lists"]["MOST"].get(site, 0), name
        assert len(got["asked"]) == len(got["report"]["requests"]), name  # every question asked is in the report
    assert total > 100
    assert played["lists"]["MOST"] == {"canvas": 20, "gradescope": 2, "panopto": 3} and played["lists"]["COURSES_READ"] == 2


def test_canvas_is_asked_its_short_list_once_each_and_only_two_courses_are_looked_into(played):
    asked = [got["address"].split("?")[0] for got in one(played, "canvas")["asked"]]
    per_course = ["assignment_groups", "grading_standards", "modules", "tabs", "pages", "files", "quizzes"]
    assert asked == (["/api/v1/users/self", "/api/v1/courses"] + [f"/api/v1/courses/{course}/{part}" for course in (1777, 2777) for part in per_course]
                     + ["/api/v1/announcements", "/api/v1/planner/items"])
    assert not any("3777" in got["address"] or "4777" in got["address"] for got in one(played, "canvas")["asked"])  # the third course, and the one closed by date
    # A course closed by its dates is passed over, wherever it stands in the list: asking about it would only be refused.
    closed = one(played, "canvas_closed_first")
    assert len(closed["asked"]) == 12 and not any("4777" in got["address"] for got in closed["asked"])
    assert closed["report"]["canvas"]["courses"]["closed_by_date"] == 1 and closed["report"]["canvas"]["looked_into"] == 1


def courses_asked(got):
    """Which lists of courses a play asked for, and which courses it then looked into, in order."""
    lists = [re.search(r"enrollment_state=(\w+)", asked["address"]).group(1) for asked in got["asked"] if asked["address"].startswith("/api/v1/courses?")]
    looked = [found.group(1) for asked in got["asked"] if (found := re.match(r"/api/v1/courses/(\d+)/assignment_groups", asked["address"]))]
    return lists, looked


def test_between_two_terms_the_finished_courses_are_looked_into(played):
    """Canvas counts a course as current by its dates. Over a break that list is empty, or holds only a shell with no
    dates, and a check of that alone learned nothing about real course work: the two it read were whichever came first."""
    assert courses_asked(one(played, "canvas")) == (["active"], ["1777", "2777"])  # two current courses with dates: nothing more is asked
    between = one(played, "canvas_between_terms")
    assert courses_asked(between) == (["active", "completed"], ["6777", "5777"])  # the one that ended last first; never the one closed by its dates
    assert len(between["asked"]) == 19 and between["report"]["outcome"] == READ
    found = between["report"]["canvas"]
    assert found["courses"]["count"] == 0 and found["finished"]["count"] == 4 and found["finished"]["closed_by_date"] == 1 and found["looked_into"] == 2
    assert [course["chosen"] for course in found["course"]] == [{"from": "finished", "the_tabs": False, "dated": True}] * 2
    assert found["course"][0]["assignment_groups"]["assignments"] == 6
    assert {"mark": "yes", "text": "Courses: 0 current and 4 finished found."} in between["lines"]
    assert {"mark": "yes", "text": "Course 1 (a finished one): 6 assignments in 3 groups. Instructions came for 3, and 2 are done on another site."} in between["lines"]
    # Only a shell is current: one finished course and the shell, since a course with no dates may be real at a school that sets none.
    shells = one(played, "canvas_shells_only")
    assert courses_asked(shells) == (["active", "completed"], ["6777", "3777"])
    assert [course["chosen"] for course in shells["report"]["canvas"]["course"]] == [{"from": "finished", "the_tabs": False, "dated": True}, {"from": "current", "the_tabs": False, "dated": False}]
    # The course the tab is on is the one the user meant, whichever list it is on. It comes first.
    tab = one(played, "canvas_tab_on_a_finished_course")
    assert courses_asked(tab) == (["active", "completed"], ["5777", "1777"])
    assert [course["chosen"] for course in tab["report"]["canvas"]["course"]] == [{"from": "finished", "the_tabs": True, "dated": True}, {"from": "current", "the_tabs": False, "dated": True}]
    assert one(played, "canvas")["report"]["canvas"]["course"][0]["chosen"] == {"from": "current", "the_tabs": True, "dated": True}
    # The weeks around today are asked for, back as well as ahead: over a break the weeks ahead are empty.
    assert one(played, "canvas")["asked"][-1]["address"] == "/api/v1/planner/items?start_date=2026-11-24&end_date=2027-01-19&per_page=50"


def test_a_check_that_found_no_real_work_says_so_with_a_cross(played):
    """Ticks beside two empty courses read as a check that went well."""
    empty = one(played, "canvas_no_work")
    assert {"mark": "no", "text": "Neither course looked into has any work in it. Open a course that has, in this tab, and press Check again."} in empty["lines"]
    none = one(played, "canvas_by_page")
    assert none["report"]["canvas"]["looked_into"] == 0 and none["report"]["canvas"]["course"] == []
    assert [line["mark"] for line in none["lines"][1:3]] == ["no", "no"] and none["lines"][2]["text"].startswith("No course is open to look into")
    assert not any("has any work" in line["text"] or "No course is open" in line["text"] for line in one(played, "canvas")["lines"])


def test_a_course_number_too_long_for_a_programs_numbers_is_asked_for_as_text(played):
    """Canvas writes a course kept in another part of its system as a number of eighteen digits or so. Read as a number it
    is rounded, and the rounded number is another course, or none."""
    got = one(played, "canvas_long_ids")
    wheres = [asked["address"] for asked in got["asked"]]
    assert sum("/courses/107770000000012345/" in where for where in wheres) == 7 and "course_107770000000012345&" in wheres[-2]
    assert not any("10777000000001235" in where for where in wheres)  # what the number is rounded to
    assert got["report"]["canvas"]["looked_into"] == 1


def test_nothing_of_an_answer_but_a_courses_number_goes_into_an_address(played):
    """Ids that are really addresses, or paths out of the course, are passed over; the one real number is used."""
    got = one(played, "canvas_hostile_ids")
    wheres = [asked["address"] for asked in got["asked"]]
    assert len(wheres) == 12 and sum("/courses/3777/" in where for where in wheres) == 7
    assert not any(word in where.lower() for where in wheres for word in ("logout", "evil", "secret", "..", "object"))
    assert got["report"]["canvas"]["looked_into"] == 1 and got["report"]["outcome"] == READ
    # Panopto: a folder id that is a path, an id of a lecture that is not built as Panopto's are, and captions addresses
    # that are on another site, sign out, or are unknown, are never asked for.
    assert [asked["address"].split("?")[0] for asked in one(played, "panopto_bare_list")["asked"]] == ["/Panopto/api/v1/users/me/sessions/viewed", "/Panopto/Pages/Transcription/GenerateSRT.ashx"]
    assert [asked["address"] for asked in one(played, "panopto_no_ids")["asked"]] == ["/Panopto/api/v1/users/me/sessions/viewed"]
    assert [asked["address"] for asked in one(played, "panopto_401_on_an_odd_lecture")["asked"]] == ["/Panopto/api/v1/users/me/sessions/viewed"]  # the tab's own address is no better trusted
    for name, why in (("panopto_caption_elsewhere", "it is on another site"), ("panopto_caption_signs_out", "not an address this check knows as captions"),
                      ("panopto_caption_unknown", "not an address this check knows as captions")):
        got = one(played, name)
        assert len(got["asked"]) == 2 and got["report"]["panopto"]["caption"] == {"asked": False, "why": why}, name
        assert not any("logout" in asked["address"].lower() or "download" in asked["address"].lower() for asked in got["asked"])


def test_a_second_press_is_answered_by_the_check_under_way(played):
    assert played["twice"] == {"same": True, "asked": 18, "most": 1}


# ------------------------------------------------------------ (3) not signed in: stop at once, and say so


@pytest.mark.parametrize("name, asked, at", [
    ("canvas_signed_out", 1, "/api/v1/users/self"),  # a 401, in Canvas's own word for it
    ("canvas_sign_in_page", 1, "/api/v1/users/self"),  # sent to the sign-in page
    ("canvas_signed_out_midway", 3, "/api/v1/courses/:id/assignment_groups"),
    ("canvas_signed_out_other_words", 1, "/api/v1/users/self"),  # a 401 to the first question is "not signed in", whatever its words
    ("canvas_signed_out_by_header", 3, "/api/v1/courses/:id/assignment_groups"),  # later, the header Canvas sends only to someone signed out says it
    ("canvas_refused_then_out", 5, "/api/v1/courses/:id/grading_standards"),  # a 401 in words it doesn't know: it asks who is signed in, once
    ("gradescope_signed_out", 1, "/account"),
    ("gradescope_sign_in_page", 1, "/account"),
    ("gradescope_401", 1, "/account"),
    ("panopto_401", 1, "/Panopto/api/v1/users/me/sessions/viewed"),
    ("panopto_sign_in_page", 1, "/Panopto/api/v1/users/me/sessions/viewed"),
])
def test_a_401_or_a_sign_in_page_stops_the_check_at_once_and_is_said(played, name, asked, at):
    got = one(played, name)
    report = got["report"]
    assert report["outcome"] == NOT_SIGNED_IN and report["stopped_at"] == at
    assert len(got["asked"]) == asked and len(report["requests"]) == asked  # nothing was asked after it
    assert got["lines"][0]["mark"] == "no" and "signed in" in got["lines"][0]["text"]
    section = report[report["site"]]
    if asked == 1:
        assert section == {}  # stopped at the first question: nothing was read
    else:
        assert set(section) == {"self", "courses", "looked_into", "course"} and len(section["course"]) == 1  # what was read before the stop is kept, and nothing comes after it


def test_a_sign_in_page_is_told_by_where_it_led_or_by_its_password_box(played):
    assert one(played, "canvas_sign_in_page")["report"]["requests"][0] == {"address": "/api/v1/users/self", "status": 200, "ms": 5, "kind": "page", "length": "200-2k", "next_page": False,
                                                                           "rate_limit": {"remaining": True, "cost": True}, "redirected": True, "note": "a sign-in page"}
    assert one(played, "gradescope_sign_in_page")["report"]["requests"][0]["note"] == "a sign-in page"  # nothing led there: the page itself asks for a password
    assert "redirected" not in one(played, "gradescope_sign_in_page")["report"]["requests"][0]


def test_a_refusal_is_not_taken_for_being_signed_out(played):
    """Canvas says 401 at some schools for "you may not see this", which most students get for a course's grading scales. That
    is written down and the check goes on: stopping there would learn nothing. Only "not signed in" ends it."""
    whole = one(played, "canvas")["report"]
    assert whole["outcome"] == READ and len(whole["requests"]) == 18
    refused = [entry for entry in whole["requests"] if entry.get("note") == "refused"]
    assert [(entry["address"], entry["status"]) for entry in refused] == [("/api/v1/courses/:id/grading_standards", 401)]
    assert whole["canvas"]["course"][1]["grading_standards"] == {"status": 401, "answered": False}
    # In words it doesn't know (a school in another language): it asks who is signed in, once, and goes on if someone is.
    other = one(played, "canvas_refused_in_other_words")
    wheres = [asked["address"] for asked in other["asked"]]
    assert other["report"]["outcome"] == READ and len(wheres) == 19 and wheres.count("/api/v1/users/self") == 2
    assert wheres[3:5] == ["/api/v1/courses/1777/grading_standards", "/api/v1/users/self"]
    assert [entry["status"] for entry in other["report"]["requests"] if entry.get("note") == "refused"] == [401, 401, 401]


@pytest.mark.parametrize("name, asked, outcome", [
    ("canvas_slow_down", 2, "asked to slow down"),
    ("canvas_no_answer", 1, "no answer"),
    ("canvas_stops_answering", 6, "no answer"),  # twice in a row
    ("canvas_person", 1, "asked to prove you are a person"),
    ("gradescope_person", 1, "asked to prove you are a person"),
    ("other_said_canvas", 1, "did not answer as expected"),
    ("other_said_canvas_answers_data", 1, "did not answer as expected"),
    ("panopto_403", 1, "the site refused the question"),
])
def test_what_else_stops_a_check_at_once(played, name, asked, outcome):
    got = one(played, name)
    assert got["report"]["outcome"] == outcome and len(got["asked"]) == asked
    assert got["lines"][0]["mark"] == "no"


def test_a_site_has_to_answer_as_canvas_does_before_a_field_of_it_is_named(played):
    """The user can say a site is Canvas, and a site's address can begin with the word. Neither makes it Canvas: a site
    that answers the first question with data of its own, keyed by people's names, had those names written down as fields."""
    got = one(played, "other_said_canvas_answers_data")
    assert got["report"]["recognised_by"] == "you" and got["report"]["canvas"] == {} and len(got["report"]["requests"]) == 1
    assert got["lines"][0] == {"mark": "no", "text": "This site didn't answer the way Canvas does, so the check stopped."}
    assert "fields" in one(played, "canvas")["report"]["canvas"]["self"]  # Canvas's own answer is taken


def test_one_question_that_fails_is_written_down_and_the_rest_are_still_asked(played):
    report = one(played, "canvas_one_failure")["report"]
    assert report["outcome"] == READ and len(report["requests"]) == 18
    assert report["requests"][4] == {"address": "/api/v1/courses/:id/modules", "status": 0, "ms": 5, "failed": True}
    assert report["canvas"]["course"][0]["modules"] == {"status": 0, "answered": False}
    assert report["canvas"]["course"][0]["tabs"]["answered"] is True


# ------------------------------------------------------------ (4) the shapes are right


def test_every_request_says_how_it_went(played):
    requests = one(played, "canvas")["report"]["requests"]
    assert requests[0] == {"address": "/api/v1/users/self", "status": 200, "ms": 5, "kind": "data", "length": "200-2k", "next_page": False, "rate_limit": {"remaining": True, "cost": True}, "guard": True}
    assert requests[1] == {"address": "/api/v1/courses", "status": 200, "ms": 5, "kind": "data", "length": "2k-20k", "next_page": True, "rate_limit": {"remaining": True, "cost": True}, "guard": True}
    assert "guard" not in requests[2] and requests[2]["next_page"] is False
    assert [entry["status"] for entry in requests] == [200] * 10 + [401, 200, 200, 404, 403, 200, 200, 200]


def test_canvas_courses(played):
    courses = one(played, "canvas")["report"]["canvas"]["courses"]
    assert {key: courses[key] for key in ("status", "answered", "count", "closed_by_date", "grading_standard_set", "weighted_groups")} == {
        "status": 200, "answered": True, "count": 4, "closed_by_date": 1, "grading_standard_set": 1, "weighted_groups": 1}
    assert one(played, "canvas")["report"]["canvas"]["looked_into"] == 2
    # Where the links in a syllabus lead, as counts: it is often little more than a link to a file, and its length doesn't show that.
    assert courses["syllabus"] == {"field": 3, "with_text": 1, "lengths": {**BUCKETS, "0": 2, "2k-20k": 1},
                                   "links": {"looked_through": 1, "with_links": 1, "to_files": 2, "to_pages": 1, "outside": {"youtube": 1, "other": 1}}}
    assert courses["grading_scheme"] == {"field": 2, "with_rows": 1}  # the letter cut-offs come with the course when asked for: whether they came, never what they are
    # A score came for one course, the place for one came empty for another, and a third has no place for one. The score itself is nowhere.
    assert courses["scores"]["enrolled"] == 3 and courses["scores"]["field"] == 2 and courses["scores"]["value"] == 1 and courses["scores"]["hidden"] == 1
    assert courses["scores"]["fields"] == {"computed_current_grade": 1, "computed_current_score": 2, "computed_final_grade": 1, "computed_final_score": 2, "enrollment_state": 3, "role": 3,
                                           "type": 3, "user_id": 3}
    assert courses["term"] == {"present": 2, "fields": {"end_at": 2, "id": 2, "name": 2, "start_at": 2}}
    assert courses["states"] == {"available": 2, "other": 1}
    assert courses["fields"]["syllabus_body"] == 3 and courses["fields"]["term"] == 2 and "access_restricted_by_date" not in courses["fields"]


def test_each_course_looked_into_says_what_its_own_row_held(played):
    """The sums over all courses can't be joined to the two that were read: which of them weighs its groups, has a scale
    set, came with a score. So each says it for itself, in yes or no and a few fixed words."""
    first, second = one(played, "canvas")["report"]["canvas"]["course"]
    assert first["about"] == {"as": ["student"], "weighted": True, "standard_set": True, "scheme_rows": True, "syllabus": "2k-20k", "score": "came", "hidden": False}
    assert second["about"] == {"as": ["other"], "weighted": False, "standard_set": False, "scheme_rows": False, "syllabus": "0", "score": "empty", "hidden": True}
    helper = one(played, "canvas_between_terms")["report"]["canvas"]["course"][0]["about"]
    assert helper["as"] == ["ta"] and helper["score"] == "no place"  # someone who helps teach a course is shown more of it than a student is


def test_canvas_assignments(played):
    work = one(played, "canvas")["report"]["canvas"]["course"][0]["assignment_groups"]
    assert {key: work[key] for key in ("status", "answered", "groups", "weighted", "with_rules", "assignments", "with_rubric", "locked", "locked_with_text", "with_due", "with_points")} == {
        "status": 200, "answered": True, "groups": 3, "weighted": 2, "with_rules": 1, "assignments": 6, "with_rubric": 1, "locked": 1, "locked_with_text": 0, "with_due": 5, "with_points": 5}
    assert work["submission_types"] == {"online_text_entry": 1, "online_upload": 1, "online_quiz": 1, "external_tool": 3, "on_paper": 1, "other": 1}
    assert work["grading_types"] == {"pass_fail": 1, "percent": 1, "letter_grade": 1, "points": 1, "other": 1}
    assert work["instructions"] == {"with_text": 3, "lengths": {**BUCKETS, "0": 3, "1-200": 2, "2k-20k": 1},
                                    "links": {"looked_through": 3, "with_links": 1, "to_files": 0, "to_pages": 0, "outside": {"google": 1}}}
    assert work["attempts"] == {"unlimited": 1, "one": 1, "several": 1, "not said": 3}
    # Done on another site: how many, how many of those still came with words of their own, and where they lead.
    # One of Canvas's own newer quizzes is built as an outside tool and is not one: it is counted apart.
    assert work["outside_tools"] == {"count": 2, "with_text": 1, "kinds": {"gradescope": 1, "other": 1}, "canvas_own_quizzes": 1}
    assert work["group_fields"] == {"assignments": 2, "group_weight": 3, "id": 3, "name": 3, "position": 3, "rules": 2}
    empty = one(played, "canvas")["report"]["canvas"]["course"][1]["assignment_groups"]
    assert empty["groups"] == 1 and empty["assignments"] == 0 and empty["submission_types"] == {} and empty["outside_tools"] == {"count": 0, "with_text": 0, "kinds": {}, "canvas_own_quizzes": 0}


def test_how_the_user_is_doing_is_not_counted(played):
    """What the site sends about a hand-in is a shape. How many of this student's were late or are missing, and which
    modules they have finished, is how they are doing: the names of those fields show that Canvas says it, and that is enough."""
    first = one(played, "canvas")["report"]["canvas"]["course"][0]
    assert first["assignment_groups"]["submissions"] == {
        "present": 4, "fields": {"assignment_id": 3, "attempt": 3, "grade": 3, "id": 4, "late": 4, "missing": 4, "score": 3, "submitted_at": 3, "user_id": 3, "workflow_state": 4},
        "states": {"submitted": 1, "unsubmitted": 1, "graded": 1, "other": 1}, "score_field": 3, "score_value": 1}
    assert "states" not in first["modules"] and first["modules"]["fields"]["state"] == 3
    assert "module_states" not in played["lists"]["LISTS"]


def test_canvas_modules_tabs_files_and_the_rest(played):
    first, second = one(played, "canvas")["report"]["canvas"]["course"]
    modules = first["modules"]
    assert {key: modules[key] for key in ("count", "items_withheld", "items")} == {"count": 3, "items_withheld": 1, "items": 10}
    assert modules["types"] == {"File": 1, "Page": 1, "Assignment": 1, "SubHeader": 1, "ExternalUrl": 3, "ExternalTool": 2, "other": 1}
    assert modules["outside_links"] == {"google": 1, "youtube": 1, "other": 1}
    assert modules["outside_tools"] == {"panopto": 1, "zoom": 1}  # one by where its address ends; one that came with no address, by a whole word of its label
    tabs = first["tabs"]
    assert tabs["own"] == ["home", "syllabus", "modules", "assignments", "grades", "people"] and tabs["other_own"] == 1 and tabs["hidden"] == 1 and tabs["count"] == 11
    files = first["files"]
    assert files["kinds"] == {"pdf": 1, "slides": 1, "sheet": 1, "image": 1, "other": 1} and files["count"] == 5 and files["with_download_address"] == 4 and files["locked"] == 1
    assert files["fields"]["(other)"] == 5  # "content-type" is no name a program would give a field, so it is counted and not named
    assert first["pages"]["count"] == 3 and first["quizzes"]["count"] == 2 and first["grading_standards"]["count"] == 1
    # The list of pages is asked for with each page's words in it, since asking for one page by itself counts at Canvas
    # as the user opening it. Whether the words came this way is noted, by their length.
    assert first["pages"]["body"] == {"field": 2, "with_text": 2, "lengths": {**BUCKETS, "1-200": 2}}
    assert first["announcements"] == {"status": 200, "answered": True, "count": 2} and second["announcements"] == {"status": 200, "answered": True, "count": 1}
    assert second["pages"] == {"status": 404, "answered": False} and second["files"] == {"status": 403, "answered": False}
    assert second["tabs"]["own"] == ["home", "grades"] and second["modules"]["count"] == 0


def test_canvas_the_weeks_ahead(played):
    planner = one(played, "canvas")["report"]["canvas"]["planner"]
    assert {key: planner[key] for key in ("status", "answered", "count", "types", "with_handed_in_state")} == {
        "status": 200, "answered": True, "count": 5, "types": {"assignment": 2, "quiz": 1, "calendar_event": 1, "other": 1}, "with_handed_in_state": 1}
    # An answer that is no list is said as that, and nothing is made of it.
    odd = one(played, "canvas_not_a_list")["report"]
    assert odd["canvas"]["courses"] == {"status": 200, "answered": False} and odd["canvas"]["finished"] == {"status": 200, "answered": False}
    assert odd["canvas"]["looked_into"] == 0 and odd["canvas"]["course"] == [] and len(odd["requests"]) == 4


def test_gradescope(played):
    got = one(played, "gradescope")
    report = got["report"]
    assert [asked["address"] for asked in got["asked"]] == ["/account", "/courses/1777"]  # a course the user is a student in, not the one they teach
    assert report["outcome"] == READ and [entry["kind"] for entry in report["requests"]] == ["page", "page"]
    assert report["gradescope"]["account"] == {
        "status": 200, "answered": True, "page": "signed in", "course_boxes": 3, "taught_boxes": 1, "boxes_as_read": 3, "boxes_by_class": 3, "boxes_with_short_name": 3, "boxes_with_full_name": 3,
        "links_to_a_course": 5, "elements_named_like_a_box": 17, "term_headings": 3, "term_headings_season_year": 3, "boxes_saying_how_many": 2, "boxes_saying_some": 2}
    assert report["gradescope"]["course"] == {
        "chosen_by": "a box that says it has assignments", "status": 200, "answered": True, "list": True, "columns": 5, "known_columns": ["name", "status", "released", "due"], "other_columns": 1,
        "rows": 8,  # the rows of the course's own list: the table of the hand-in dialog is not counted
        "rows_first_cell_th": 8, "rows_as_read": 8, "rows_with_time": 5, "rows_with_due_mark": 5, "rows_with_due_time": 4, "rows_with_late_due": 1,
        "due_stamps": {"date time +hhmm": 4, "other": 1},
        "statuses": {"no submission": 3, "submitted": 1, "a score": 1, "graded": 1, "late": 1, "other": 1}, "status_found_in": {"text_class": 8, "status_class": 0, "first_cell": 0},
        "standing_as_read": {"not handed in": 3, "handed in": 3, "nothing said": 2},
        "names": {"to_a_submission": 2, "other_links": 1, "buttons": 1, "buttons_as_read": 1, "plain": 4}}
    assert one(played, "gradescope_no_list")["report"]["gradescope"]["course"] == {
        "chosen_by": "a box that says it has assignments", "status": 200, "answered": True, "list": False, "tables": 1, "tables_named_like_a_list": 0, "times": 1, "rows_marked_as_assignments": 0}
    assert one(played, "gradescope_course_gone")["report"]["gradescope"]["course"] == {"chosen_by": "a box that says it has assignments", "status": 404, "answered": False}
    taught = one(played, "gradescope_only_taught")
    assert len(taught["asked"]) == 1 and taught["report"]["gradescope"]["account"]["course_boxes"] == 0 and "course" not in taught["report"]["gradescope"]


def test_gradescope_is_held_to_the_rules_noirs_own_reader_goes_by(played):
    """Noir's reader of Gradescope takes a row only when its name is in a heading cell, reads where a row stands from the
    first plain cell's opening words, and a due moment only when it is written one of a few ways. A check that counted
    looser things than those said "it is all there" of a page the reader would get nothing from."""
    pure = played["pure"]
    assert pure["stamps"] == ["date time +hhmm", "date time +hh:mm", "date time Z", "no zone", "no zone", "other", "other", "other", "other"]
    assert pure["standings"] == ["not handed in", "not handed in", "handed in", "handed in", "handed in", "handed in", "handed in", "nothing said", "nothing said", "nothing said"]
    assert played["lists"]["STANDINGS"] == ["not handed in", "handed in", "nothing said"]
    assert played["lists"]["STAMP_KINDS"] == ["date time +hhmm", "date time +hh:mm", "date time Z", "no zone", "other"]
    # How each due moment is written, and never when it is.
    stamps = one(played, "gradescope_stamps")["report"]["gradescope"]["course"]
    assert stamps["due_stamps"] == {"date time +hhmm": 1, "date time +hh:mm": 1, "date time Z": 1, "no zone": 2, "other": 1} and stamps["rows_with_due_time"] == 5 and stamps["rows"] == 6
    # Rows whose name is in a plain cell: there, and passed over by the reader. The line about them has a cross.
    plain = one(played, "gradescope_plain_cells")
    course = plain["report"]["gradescope"]["course"]
    assert {key: course[key] for key in ("rows", "rows_first_cell_th", "rows_as_read", "status_found_in", "standing_as_read")} == {
        "rows": 3, "rows_first_cell_th": 1, "rows_as_read": 1, "status_found_in": {"text_class": 2, "status_class": 0, "first_cell": 1}, "standing_as_read": {"handed in": 1}}
    assert {"mark": "no", "text": "Rows built the way Noir's own reader takes them: 1 of 3."} in plain["lines"]
    assert {"mark": "yes", "text": "Rows built the way Noir's own reader takes them: 8 of 8."} in one(played, "gradescope")["lines"]
    # A box the reader finds though the page gives it no class of a box, and how many boxes hold each of the two names the reader looks for.
    account = one(played, "gradescope_unclassed_box")["report"]["gradescope"]["account"]
    assert {key: account[key] for key in ("course_boxes", "boxes_as_read", "boxes_by_class", "boxes_with_short_name", "boxes_with_full_name")} == {
        "course_boxes": 1, "boxes_as_read": 1, "boxes_by_class": 0, "boxes_with_short_name": 1, "boxes_with_full_name": 0}


def test_gradescope_looks_into_a_course_that_has_work_and_says_what_it_found_when_the_page_is_built_another_way(played):
    # The first course is new and says it has no assignments yet: the one that says it has some is looked into.
    first = one(played, "gradescope_first_box_empty")
    assert [asked["address"] for asked in first["asked"]] == ["/account", "/courses/1777"]
    assert first["report"]["gradescope"]["account"]["boxes_saying_how_many"] == 2 and first["report"]["gradescope"]["account"]["boxes_saying_some"] == 1
    # The page of courses built another way: the report says what is there instead, and the course the tab is on is
    # still looked at, since its list is the page Noir's reader depends on most. Failing that, the first course the page links to.
    rebuilt = one(played, "gradescope_rebuilt")
    account = rebuilt["report"]["gradescope"]["account"]
    assert account["course_boxes"] == 0 and account["links_to_a_course"] == 2 and account["elements_named_like_a_box"] == 0 and account["page"] == "signed in"
    assert [asked["address"] for asked in rebuilt["asked"]] == ["/account", "/courses/1777"] and rebuilt["report"]["gradescope"]["course"]["chosen_by"] == "the tab's address"
    assert rebuilt["report"]["gradescope"]["course"]["rows"] == 8
    assert {"mark": "no", "text": "The page links to 2 courses, but not built the way this check looks for them."} in rebuilt["lines"]
    linked = one(played, "gradescope_rebuilt_from_the_list")
    assert [asked["address"] for asked in linked["asked"]] == ["/account", "/courses/2777"] and linked["report"]["gradescope"]["course"]["chosen_by"] == "a link to a course"
    # A course's page with no list of the name this check knows: what is there instead.
    renamed = one(played, "gradescope_renamed_list")
    assert renamed["report"]["gradescope"]["course"] == {"chosen_by": "a box that says it has assignments", "status": 200, "answered": True, "list": False, "tables": 1, "tables_named_like_a_list": 1,
                                                         "times": 0, "rows_marked_as_assignments": 1}
    assert renamed["lines"][2] == {"mark": "no", "text": "The course looked into: its page came, but the list of assignments was not found on it. 1 row is marked as an assignment's."}


def test_panopto(played):
    got = one(played, "panopto")
    report = got["report"]
    assert report["outcome"] == READ and len(got["asked"]) == 3
    assert [entry["address"] for entry in report["requests"]] == ["/Panopto/api/v1/users/me/sessions/viewed", "/Panopto/api/v1/folders/:id/sessions", "/Panopto/Pages/Transcription/GenerateSRT.ashx"]
    address_fields = {"CaptionDownloadUrl": 1, "EmbedUrl": 1, "ViewerUrl": 1}
    assert report["panopto"]["viewed"] == {
        "status": 200, "answered": True, "wrapper_fields": {"Results": 1}, "count": 3,
        "first_fields": {"CreatedBy": 1, "Description": 1, "Duration": 1, "Folder": 1, "FolderDetails": 1, "Id": 1, "MostRecentViewPosition": 1, "Name": 1, "StartTime": 1, "Urls": 1},
        "first_address_fields": address_fields, "with_caption_address": 2}
    assert report["panopto"]["folder"] == {"asked": True, "status": 200, "answered": True, "count": 4, "first_address_fields": address_fields, "with_caption_address": 2}
    # What kind of thing came, how long, and how its address was got: not a word of it.
    assert report["panopto"]["caption"] == {"asked": True, "by": "an address that came", "status": 200, "kind": "srt", "length": "200-2k"}
    assert one(played, "panopto_caption_a_page")["report"]["panopto"]["caption"] == {"asked": True, "by": "an address that came", "status": 200, "kind": "a web page", "length": "1-200"}
    bare = one(played, "panopto_bare_list")["report"]["panopto"]
    assert bare["viewed"]["wrapper_fields"] == {} and bare["viewed"]["count"] == 1
    assert bare["folder"] == {"asked": False, "why": "no folder id came with the first lecture"}
    assert one(played, "panopto_no_ids")["report"]["panopto"]["caption"] == {"asked": False, "why": "no caption address came"}


def test_panopto_captions_are_asked_for_even_when_no_list_names_them(played):
    """Getting a lecture's words is what Panopto is wanted for, and its list of what was watched is believed to name no
    captions at all: the first check never asked for any, and a real run would have come back knowing nothing about them."""
    srt = "/Panopto/Pages/Transcription/GenerateSRT.ashx"
    # The folder's list names them where the watched list doesn't: the first address either names is the one asked.
    named = one(played, "panopto_folder_names_captions")
    assert [asked["address"].split("?")[0] for asked in named["asked"]] == ["/Panopto/api/v1/users/me/sessions/viewed", "/Panopto/api/v1/folders/a7770000-0000-4000-8000-000000001900/sessions", srt]
    assert named["report"]["panopto"]["viewed"]["with_caption_address"] == 0 and named["report"]["panopto"]["folder"]["with_caption_address"] == 1
    assert named["report"]["panopto"]["caption"]["by"] == "an address that came" and named["asked"][2]["address"].endswith("000000001002&language=0")
    # Neither names any: the address Panopto's own pages use, for the first lecture, whose id is used only if it is built as Panopto's are.
    usual = one(played, "panopto_usual_address")
    assert usual["asked"][2]["address"] == srt + "?id=a7770000-0000-4000-8000-000000001001&language=0"
    assert usual["report"]["panopto"]["caption"] == {"asked": True, "by": "the usual address, for the first lecture", "status": 200, "kind": "srt", "length": "200-2k"}
    assert {"mark": "yes", "text": "The first lecture's captions: they came as a captions file. Nothing of them was kept."} in usual["lines"]
    assert one(played, "panopto_bare_list")["report"]["panopto"]["caption"]["by"] == "the usual address, for the first lecture"
    for name in ("panopto", "panopto_folder_names_captions", "panopto_usual_address"):
        assert len(one(played, name)["asked"]) == 3, name  # never more than three questions


def test_panopto_refusing_its_list_is_not_the_end_when_a_lecture_is_open(played):
    """Panopto's lists are made for programs with a pass of their own, and may refuse a browser's sign-in with the very
    answer it gives someone signed out. That says nothing about captions, which its own pages get another way."""
    for name, status in (("panopto_401_on_a_lecture", 401), ("panopto_403_on_a_lecture", 403)):
        got = one(played, name)
        assert got["report"]["outcome"] == READ, name
        assert [asked["address"] for asked in got["asked"]] == ["/Panopto/api/v1/users/me/sessions/viewed", "/Panopto/Pages/Transcription/GenerateSRT.ashx?id=a7770000-0000-4000-8000-000000001005&language=0"]
        assert got["report"]["panopto"] == {"viewed": {"status": status, "answered": False},
                                            "caption": {"asked": True, "by": "the usual address, for the lecture in this tab", "status": 200, "kind": "srt", "length": "200-2k"}}
        assert got["report"]["requests"][0]["note"] == "refused"
        assert [line["mark"] for line in got["lines"][:2]] == ["no", "yes"] and got["lines"][1]["text"].startswith("This lecture's captions: they came as a captions file.")
    # With no lecture open there is nothing left to ask. A 403 is said as what it is, and not as "something unexpected".
    refused = one(played, "panopto_403")
    assert refused["report"]["outcome"] == "the site refused the question" and refused["report"]["panopto"] == {} and len(refused["asked"]) == 1
    assert "Save the report" in refused["lines"][0]["text"] and refused["lines"][1]["text"].startswith("Open any lecture in this tab")
    # The captions themselves answering with a sign-in page is plainly "not signed in".
    out = one(played, "panopto_401_on_a_lecture_signed_out")
    assert out["report"]["outcome"] == NOT_SIGNED_IN and len(out["asked"]) == 2 and "caption" not in out["report"]["panopto"]
    assert out["lines"][0] == {"mark": "no", "text": "You're not signed in to Panopto in this browser."}


# ------------------------------------------------------------ (5) a site that is none of the three is asked nothing


def test_a_site_that_is_none_of_the_three_is_asked_nothing(played):
    got = one(played, "other")
    assert got["asked"] == [] and got["report"] == {"check": "noir check", "version": 1, "site": "other", "recognised_by": "nobody", "outcome": NOT_ONE, "requests": []}
    assert got["lines"] == [{"mark": "no", "text": "This doesn't look like Canvas, Gradescope or Panopto, so nothing was read."}]
    # The one way out is the user saying it is Canvas: one question, and the check stops when the answer is not Canvas's.
    said = one(played, "other_said_canvas")
    assert said["report"]["recognised_by"] == "you" and [asked["address"] for asked in said["asked"]] == ["/api/v1/users/self"]
    assert one(played, "other_said_gradescope")["asked"] == [] and one(played, "other_said_gradescope")["report"]["site"] == "other"  # there is no such way out for the other two
    # A page that would send a relative address to another site is not read at all.
    away = one(played, "points_away")
    assert away["asked"] == [] and away["report"]["outcome"] == "nothing read: this page sends its addresses to another site"


def test_which_site_a_page_is(played):
    assert played["pure"]["sites"] == ["canvas", "canvas", "other", "gradescope", "gradescope", "other", "panopto", "panopto", "other", "canvas", "other", "other"]
    assert one(played, "canvas_by_page")["report"]["recognised_by"] == "the page" and len(one(played, "canvas_by_page")["asked"]) == 4
    assert one(played, "panopto_by_path")["report"]["site"] == "panopto"
    assert played["pure"]["names"] == ["noir-check-canvas.json", "noir-check-gradescope.json", "noir-check-panopto.json", "noir-check-site.json", "noir-check-site.json", "noir-check-site.json",
                                       "noir-check-background.json"]  # the last is the answer about reading in the background, when it is a report of its own
    assert [one(played, name)["file"] for name in ("canvas", "gradescope", "panopto")] == ["noir-check-canvas.json", "noir-check-gradescope.json", "noir-check-panopto.json"]


# ------------------------------------------------------------ what the user reads


def test_the_lines_are_about_a_dozen_and_plain(played):
    whole = one(played, "canvas")["lines"]
    assert 9 <= len(whole) <= 13
    assert whole[0] == {"mark": "yes", "text": "You are signed in, and Canvas answered."}
    assert whole[-1] == {"mark": "", "text": "18 questions asked, one at a time. 15 answered."}
    assert {"mark": "no", "text": "Course 2: also 0 modules, 2 menu entries, 0 quizzes, 1 announcement. Did not come: pages, files, grading scales."} in whole
    for name, got in played["scenarios"].items():
        assert 1 <= len(got["lines"]) <= 13, name
        for line in got["lines"]:
            assert line["mark"] in ("yes", "no", "") and not JARGON.search(line["text"]) and "/" not in line["text"], (name, line)
    assert played["background"]["worked"][-1] == {"mark": "yes", "text": "Reading in the background: it worked."}
    assert played["background"]["signed_out"][-1] == {"mark": "no", "text": "Reading in the background: it did not work. Canvas answered as if you weren't signed in."}
    assert played["background"]["refused"][-1] == {"mark": "", "text": "Reading in the background: you said no, so nothing was asked."}
    assert played["background"]["alone"] == [{"mark": "yes", "text": "Reading in the background: it worked."}]  # finished after the little window had closed once: a small report of its own
    # For Panopto, "not signed in" may itself be what the check was after: the user is told to save it, and what to try next.
    assert "If you are, save the report: that is worth knowing." in one(played, "panopto_401")["lines"][1]["text"]
    assert one(played, "panopto_sign_in_page")["lines"][1]["text"] == "Sign in the way you always do, then press Check this site again."  # a sign-in page is plainly that


def test_the_little_window_says_what_will_happen_in_plain_words():
    page = read("popup.html")
    text = " ".join(re.sub(r"<[^>]+>", " ", page).split())
    for said in ("reads a few of this site's own data addresses, once, with the sign-in this browser already has", "counts and the names of data fields only",
                 "No names of people or courses, no text, no scores", "Nothing is sent anywhere. You choose whether to save the report",
                 "Canvas's rules don't allow programs to read it. This reads once, and only what your own Canvas pages already load"):
        assert said in text, said
    for label in ("Check this site", "Save the report", "Check reading in the background", "It is Canvas, check anyway"):
        assert f">{label}</button>" in page, label
    assert not JARGON.search(text)
    sentences = [said for said in re.findall(r'"([^"\n]*)"', read("popup.js")) if said.count(" ") >= 3]
    assert len(sentences) >= 4 and not any(JARGON.search(said) for said in sentences)


# ------------------------------------------------------------ (6) the helper asks the browser only for what it may, and holds no address


def test_the_helper_is_six_files_and_asks_the_browser_for_two_things():
    assert {path.name for path in HELPER.iterdir()} == FILES
    manifest = json.loads(read("manifest.json"))
    assert set(manifest) == {"manifest_version", "name", "version", "description", "action", "background", "permissions", "optional_host_permissions"}
    assert manifest["manifest_version"] == 3 and manifest["name"] == "Noir check"
    assert manifest["permissions"] == ["activeTab", "scripting"]  # no cookies, tabs, downloads or storage, and no site of its own
    assert manifest["optional_host_permissions"] == ["https://*/*"]  # asked for one site at a time, on a press
    assert manifest["action"] == {"default_title": "Noir check", "default_popup": "popup.html"}
    assert manifest["background"] == {"service_worker": "background.js"}
    assert not JARGON.search(manifest["description"])


def test_no_file_of_the_helper_holds_a_network_address(played):
    lists = played["lists"]
    known = {end for ends in list(lists["TOOL_HOSTS"].values()) + list(lists["SITE_HOSTS"].values()) for end in ends}
    own = FILES | set(lists["PATH_WORDS"])
    for name in sorted(FILES):
        text = read(name)
        assert text.count("://") == (1 if name == "manifest.json" else 0), name  # the one in the manifest is the pattern "https://*/*"
        assert "www." not in text and not re.search(r"""["'`]//\w""", text), name
        assert not re.search(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text) and "localhost" not in text, name
        # A site's name stands in the helper only as an ending on the probe's lists, which a name is compared with and never asked.
        for literal in re.findall(r"""["'`]([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)["'`]""", text):
            assert literal in own or (name == "probe.js" and literal in known) or re.fullmatch(r"\d+\.\d+\.\d+", literal), (name, literal)
    assert len(known) >= 35


def test_the_helper_can_only_ask_and_keeps_nothing():
    for name in SCRIPTS:
        text = read(name)
        assert set(re.findall(r"""method:\s*["'](\w+)["']""", text)) <= {"GET"}, name
        for never in ('"POST"', '"PUT"', '"PATCH"', '"DELETE"', "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "document.cookie", "chrome.cookies", "chrome.storage", "localStorage",
                      "sessionStorage", "indexedDB", "chrome.downloads", "chrome.webRequest", "chrome.tabs.create", "chrome.history", "window.open", "navigator.clipboard", "importScripts",
                      "eval(", "new Function", "innerHTML", "insertAdjacentHTML", "document.write"):
            assert never not in text, (name, never)
    probe, popup, background = (read(name) for name in ("probe.js", "popup.js", "background.js"))
    # The probe asks through one door, which takes the page's own sign-in to the page's own site and follows nothing elsewhere.
    assert len(re.findall(r"\bfetch\(", probe)) == 2 and "options.fetch(address, {" in probe and "root.fetch(address, init)" in probe
    assert 'method: "GET", credentials: "same-origin", mode: "same-origin", redirect: "follow"' in probe
    assert "chrome." not in probe  # it is a page's script and nothing more: no extension call of its own
    # The window itself reads nothing: it puts the probe in the tab, and asks the browser for one site on a press.
    assert "fetch(" not in popup
    assert 'files: ["probe.js"]' in popup and "globalThis.noirCheck.run(options)" in popup
    assert 'const wanted = { origins: [origin + "/*"] };' in popup and "chrome.permissions.request(wanted)" in popup
    assert 'new URLSearchParams(location.search).get("tab")' in popup  # for a play in a real browser
    # The background asks one site one question, once, and only a site the user has just allowed.
    assert len(re.findall(r"\bfetch\(", background)) == 1 and 'const QUESTION = "/api/v1/users/self";' in background
    assert 'fetch(origin + QUESTION, { method: "GET", credentials: "include", redirect: "manual"' in background
    assert 'chrome.permissions.contains({ origins: [origin + "/*"] })' in background and 'site.protocol === "https:" && site.origin === origin' in background
    assert 'chrome.runtime.getURL("popup.html")' in background  # only the helper's own window may ask it


def test_the_permission_for_the_background_question_is_always_given_back(played):
    """Some browsers close the little window when they ask their own question. The yes that followed was then left
    standing for good, with nobody to hand it back. So the background script gives the permission back itself, straight
    after its question, and gives back within five minutes a yes whose question was never asked. It keeps no answer and
    no site's name while it waits: nothing is asked with nobody there to hear."""
    worker, site = played["worker"], "https://canvas.secret-school.test"
    worked = {"asked": True, "answered": True, "status": 200, "sent_elsewhere": False, "data": True, "guard": True, "signed_in": True, "ms": 5, "worked": True, "permission_given_back": True}
    done = {"asked": 1, "held": [], "givenBack": [site + "/*"]}
    # The window stayed open: one question, asked while the yes stood, and the permission given back before the answer is handed over.
    stayed = worker["stayed"]
    assert stayed["told"] == worked and stayed["after"] == {**done, "watching": 1} and stayed["end"] == {**done, "watching": 0}
    assert stayed["question"] == {"address": site + "/api/v1/users/self", "method": "GET", "credentials": "include", "redirect": "manual", "body": False, "held": True}
    # The window closed: the yes stands and nothing is asked. Opened again within its time, the window finishes it.
    closed = worker["closed"]
    assert closed["standing"] == {"asked": 0, "held": [site + "/*"], "givenBack": [], "watching": 1}
    assert closed["told"] == worked and closed["after"] == {**done, "watching": 1} and closed["end"] == {**done, "watching": 0}
    # Nobody comes back: given back by itself, with nothing asked. The same for a site set by hand, and for one left from before the browser started.
    assert worker["left"]["standing"] == {"asked": 0, "held": [site + "/*"], "givenBack": [], "watching": 1}
    assert worker["left"]["after"] == {"asked": 0, "held": [], "givenBack": [site + "/*"], "watching": 0}
    assert worker["byHand"] == {"asked": 0, "held": [], "givenBack": ["https://*/*", "https://other.secret-site.test/*"], "watching": 0}
    assert worker["startup"] == {"asked": 0, "held": [], "givenBack": [site + "/*", "https://other.secret-site.test/*"], "watching": 0}
    # Put to sleep by the browser in the middle of a watch, the script watches again when it next starts.
    assert worker["woken"]["standing"] == {"asked": 0, "held": [site + "/*"], "givenBack": [], "watching": 1}
    assert worker["woken"]["after"] == {"asked": 0, "held": [], "givenBack": [site + "/*"], "watching": 0}
    assert worker["twice"] == {"same": True, "after": {**done, "watching": 1}}  # two words at once are one question
    # Whatever came of the question, the permission is given back.
    answers = worker["answers"]
    assert all(got["held"] == [] and got["told"]["permission_given_back"] is True and got["told"]["worked"] is False for got in answers.values())
    assert answers["signed_out"]["told"]["status"] == 401 and answers["page"]["told"]["data"] is False and answers["fails"]["told"]["answered"] is False
    assert answers["list"]["told"]["signed_in"] is False  # data came, but not who is signed in
    # One it can't give back is said as that: the helper's own manifest never has one.
    assert worker["fixed"]["told"]["permission_given_back"] is False and worker["fixed"]["after"]["asked"] == 1


def test_only_the_helpers_own_window_can_set_the_background_question_off(played):
    worker = played["worker"]
    assert worker["strangers"]["silent"] == [True] * 4  # a web page, another helper, the probe inside a tab, and any other word: no answer
    assert worker["strangers"]["after"] == {"asked": 0, "held": ["https://canvas.secret-school.test/*"], "givenBack": [], "watching": 0}
    assert worker["unallowed"] == {"told": {"asked": False, "why": "not allowed for this site"}, "after": {"asked": 0, "held": [], "givenBack": [], "watching": 0}}
    assert worker["plain"] == {"told": {"asked": False, "why": "not a secure site's address"}, "asked": 0}
    assert worker["more"] == {"told": {"asked": False, "why": "not a secure site's address"}, "asked": 0}  # a site, and nothing after it


def test_the_little_window_offers_to_finish_a_yes_that_was_left_standing():
    popup, background, page = read("popup.js"), read("background.js"), read("popup.html")
    # Nothing is waited for between the press and the browser's question: the browser only asks from inside the press itself.
    press = popup[popup.index("function background()"):popup.index("async function giveBack()")]
    assert "await" not in press[:press.index("chrome.permissions.request(wanted)")]
    assert "chrome.permissions.remove(wanted)" in press  # should the background script not answer, the window gives the permission back itself
    # Opened again with a yes standing, the first screen offers to finish the question or to give the yes back.
    assert '$("unfinished").hidden = !held;' in popup and '$("finish").addEventListener("click", background);' in popup and '$("give-back").addEventListener("click", giveBack);' in popup
    assert 'part: "background"' in popup  # finished that way, the answer is a small report of its own
    for held in ("chrome.permissions.onAdded.addListener", "chrome.runtime.onStartup.addListener", "chrome.permissions.remove({ origins: [pattern] })", "chrome.permissions.getAll()",
                 "const STAND_MS = 5 * 60 * 1000;"):
        assert held in background, held
    # The background script holds no answer and no site between a yes and its question: only when the yes is given back.
    assert re.findall(r"^(?:let|const) (\w+)", background, re.MULTILINE) == ["QUESTION", "GUARD", "STAND_MS", "AWAKE_MS", "UNEXPECTED", "until", "pulse", "under"]
    # The user is told to save first, and what to do if the window closes.
    text = " ".join(re.sub(r"<[^>]+>", " ", page).split())
    for said in ("Save the report first.", "The permission is given back straight after.", "Some browsers close this little window when they ask: if yours does, open it again and press Finish the background check.",
                 "Left alone, the permission is given back by itself within five minutes.", "Press Save the report now: the file then has this answer in it.",
                 "This is only the answer about reading in the background."):
        assert said in text, said
    for label in ("Finish the background check", "Give the permission back"):
        assert f">{label}</button>" in page, label


def test_the_little_window_says_which_site_it_is_about_to_check():
    """Gradescope or Panopto opened from inside a Canvas page is still a Canvas tab: the check read Canvas, and the user
    thought the other site had been checked. So the window names the site from the tab's address before anything is read."""
    popup, page = read("popup.js"), read("popup.html")
    assert 'id="looks"' in page and "probe.site({ location: new URL(address) })" in popup
    assert '$("looks").textContent = LOOKS[siteOf(tab.url)] || LOOKS.other;' in popup and '$("looks").hidden = false;' in popup
    assert "This tab is on Canvas, so Canvas is what gets checked. Gradescope or Panopto showing inside a Canvas page doesn't count: open it in a tab of its own to check it." in popup
    assert "This tab is on Gradescope, so Gradescope is what gets checked." in popup and "This tab is on Panopto, so Panopto is what gets checked." in popup
    assert "`Reading ${SITES[siteOf(tab.url || origin)] || \"this site\"}." in popup


def test_the_little_window_runs_no_script_of_its_own_writing():
    """The browser refuses a script written into an extension's page, and a handler written into a tag."""
    page = read("popup.html")
    assert re.findall(r"<script\b([^>]*)>(.*?)</script>", page, re.DOTALL) == [(' src="probe.js"', ""), (' src="popup.js"', "")]
    assert not re.search(r"\son\w+\s*=", page) and "javascript:" not in page and "style=" not in page
    assert re.findall(r'<link\b[^>]*href="([^"]+)"', page) == ["popup.css"]
    assert "@import" not in read("popup.css") and "url(" not in read("popup.css")


def test_the_steps_for_the_user_are_written_down():
    steps = (CHECK / "README.md").read_text(encoding="utf-8")
    for said in ("Developer mode", "Load unpacked", "helper", "Check this site", "Save the report", "Downloads", "noir-check-canvas.json", "Gradescope", "Panopto", "Remove"):
        assert said in steps, said
    assert re.search(r"(?i)don't send .*(address|password)", steps)
    # What a first run can go wrong on without anybody noticing, each said where the user meets it.
    for said in ("Choose `helper` itself, not the folder it is in",  # the folder above has no manifest in it
                 "Open one of your courses that has real work in it",  # over a break the two courses Canvas lists first can be empty ones
                 "Save before the next step",  # the browser's own question can close the little window, and an unsaved report goes with it
                 "Finish the background check", "noir-check-background.json", "given back by itself within five minutes",
                 "with Gradescope's own address in the address bar", "with Panopto's own address in the address bar",  # opened inside a Canvas page, it is Canvas that gets read
                 "If the name says canvas, the tab was on Canvas", "notice whether it asks you to sign in again", "notice whether Panopto asks you to sign in again",
                 "Have a lecture open", "A few of the counts are about you", "Never the score", "It never opens one assignment, one page or one file by itself",
                 "Any other line you didn't expect"):
        assert said in " ".join(steps.split()), said
    assert "Nothing in them is private" not in steps  # a count of your hand-ins is about you, and the steps say so
    assert "http" not in steps.lower() and "www." not in steps and "@" not in steps  # not even an example of a school's address
