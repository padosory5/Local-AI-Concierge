"""What each thing on a course's list is called, by the course's own syllabus (concierge/connections/labels.py, 26 December 2026).

The user: "in the syllabus it has everything written ... and if Noir understand that this assignment is one of these assignments on
syllabus it organizes into that listed categoray on the syllabus. If the assignment is not listed or has nothing on it then thats
when the user gets to choose what part of assignment it is. We shouldn't make every assignment if its a quiz or exam or something."

And the other half of what they wrote: a syllabus that is a PDF was fetched, and shown nowhere. Every course, name and share here is
made up. No model is asked, and nothing reaches anywhere."""

import base64
import json
from datetime import timedelta
from pathlib import Path

import pytest

from concierge.browser import SHIPPED, Helper, MemoryRegistry
from concierge.browser.host import Host
from concierge.connections import NOT_A_PART, NOT_LISTED, Connections, MemoryKeys, canvas_whole, grading, labels, markup, paper, shape
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_connections import feed_get
from tests.test_taken import NOW, SITE, by_title, course, home_of, work

PDF = Path(canvas_whole.SAMPLE_SYLLABUS)
THEATRE = ("<h3>THEA 130: Acting</h3><p>Wear something you can move in.</p><h4>Your grade</h4>"
           "<ul><li>Rehearsal journals: 25%</li><li>Scene studies: 30%</li><li>Stagecraft checks: 10%</li><li>Showcase: 35%</li></ul>")
STAGE = (work(1, "Week 9, in your own words", "Rehearsal journals"), work(2, "Two chairs, one letter", "Scene studies"), work(3, "Light board", "Stagecraft checks", quiz=True),
         work(4, "Tongue twisters", "Warm-ups"), work(5, "Breathing", "Warm-ups"), work(6, "Mirrors", "Warm-ups", days=-3))
SCORED = lambda n: {"submission": {"workflow_state": "graded", "score": n, "graded_at": "2026-12-20T09:00:00Z", "submitted_at": "2026-12-18T09:00:00Z"}}  # noqa: E731


def theatre(things=STAGE, syllabus=THEATRE, **more):
    return course(syllabus, things, name="Acting", code="THEA 130", **more)


def parts(*pairs):
    return [{"name": name, "weight": str(weight)} for name, weight in pairs]


def shares(text):
    return [(one["name"], one["weight"]) for one in grading.weights_in(markup.blocks_of(text, SITE))]


def called(mine):
    """What the lists call each thing: its part's name, "?" for one the course's list has no part for, "-" for one the user took out of the grade, "" where no list was found."""
    return {title: one["part"]["name"] if one.get("part") else "?" if one.get("unlisted") else "-" if one.get("ungraded") else "" for title, one in by_title(mine).items()}


def labels_play(folder):
    """What the page's play is handed (tests/workspace_reader.js): three made-up courses as the real window's play has them
    (evals/school/syllabus-parts), listed by a real Connections, before and after the user says what a warm-up is."""
    made, got = canvas_whole.practice(NOW)
    site, day = made["site"], lambda n: (NOW + timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    one = lambda number, of, name, when, score=None, quiz=False: {**work(number, name, "", quiz=quiz)[1], "due_at": day(when), "html_url": f"{site}/courses/{of}/assignments/{number}", **(SCORED(score) if score is not None else {})}  # noqa: E731
    link = f'<p><a class="instructure_file_link" href="{site}/courses/5/files/81/download">Syllabus</a></p>'
    chem = {"Assignments": (40, [one(51, 5, "Chains and rings", 2), one(52, 5, "Naming things", -12, 9), one(53, 5, "Mirror images", -19, 8)]), "Labs": (15, [one(54, 5, "Notebook, weeks 1 to 3", 6)]),
            "Midterms": (25, [one(55, 5, "Midterm 1", -10, 7), one(56, 5, "Midterm 2", 9)]), "Final": (20, [])}
    stage = {"Rehearsal journals": (0, [one(61, 6, "Week 9, in your own words", 1), one(62, 6, "Week 8, in your own words", -8, 10)]), "Scene studies": (0, [one(63, 6, "Two chairs, one letter", 4)]),
             "Stagecraft checks": (0, [one(64, 6, "Light board", 3, quiz=True), one(65, 6, "Rope and weight", -11, 9, quiz=True)]), "Warm-ups": (0, [one(66, 6, "Tongue twisters", 5), one(67, 6, "Breathing", -9, 10), one(68, 6, "Mirrors", -13, 10)])}
    river = {"Assignments": (0, [one(71, 7, "River walk test", 5)])}
    whole = lambda ident, name, code, syllabus, weighted, groups: {**course(syllabus, ()), "id": ident, "name": name, "code": code, "weighted": weighted,  # noqa: E731
                                                                   "groups": [{"id": f"{ident}{at}", "name": part, "weight": weight, "assignments": rows} for at, (part, (weight, rows)) in enumerate(groups.items(), 1)]}

    def listed(where, *courses):
        where.mkdir(parents=True)
        host = Host(where / "school", lambda message: None, clock=lambda: "2026-12-23T08:00:00Z")
        host.hear({"type": "hello", "version": SHIPPED, "sites": [{"site": site, "kind": "canvas", "state": "read", "at": "2026-12-23T08:00:00Z", "why": ""}]})
        for each in courses:
            host.hear({"type": "course", "site": site, "course": each})
        host.hear({"type": "read", "site": site, "kind": "canvas", "listed": [each["id"] for each in courses]})
        raw = Path(got["5/81"]["path"]).read_bytes()
        host.hear({"type": "file", "site": site, "course": "5", "file": "81", "name": "CHEM 238 syllabus.pdf", "mime": "application/pdf", "size": len(raw), "part": 0, "parts": 1, "data": base64.b64encode(raw).decode("ascii")})
        mine = Connections(path=where / "connections.json", keys=MemoryKeys(), get=feed_get(), now=lambda: NOW, helper=Helper(where / "school", registry=MemoryRegistry(), now=lambda: NOW, here=True, python="python"))
        assert mine.connect("canvas", "browser", {"agreed": True})["ok"]
        mine.check("canvas")
        return mine

    ident = lambda n: f"canvas:assignment:{n}"  # noqa: E731
    mine = listed(folder / "a", whole("5", "Organic Chemistry", "CHEM 238", link, True, chem), whole("6", "Acting", "THEA 130", THEATRE, False, stage), whole("7", "Rivers", "GEOG 312", "<p>We walk the river in week 2, so bring boots.</p>", False, river))
    play = {"first": mine.listing(), "sheets": {name: mine.course("canvas", name) for name in ("CHEM 238", "THEA 130", "GEOG 312")}, "pictures": mine.course_pictures("canvas", "CHEM 238", ["0/p0", "0/p1"])["pics"]}
    play["one"] = mine.part_as(ident(66), "Rehearsal journals")["listing"]
    play["every"] = mine.part_as([ident(67), ident(68)], "Rehearsal journals")["listing"]
    assert mine.part_as([ident(67), ident(68)], "")["ok"]
    play["none"] = mine.part_as(ident(66), labels.NOT_GRADED)["listing"]
    kept = {part: rows for part, rows in stage.items() if part in ("Rehearsal journals", "Warm-ups")}
    kept["Assignments"] = kept.pop("Warm-ups")
    kept["Assignments"] = (0, [one(66, 6, "Tongue twisters", 5), one(67, 6, "Breathing", -9, 10)])
    play["site"] = listed(folder / "b", whole("6", "Acting", "THEA 130", "<p>Bring the play.</p>", False, {**kept, "Scene studies": stage["Scene studies"]})).listing()
    # How else a syllabus that is a file can stand, each the sheet the engine gave with that one line changed as it changes it.
    sheet = play["sheets"]["CHEM 238"]
    bare = {key: value for key, value in sheet["syllabus_files"][0].items() if key not in ("pics", "pages", "more")}
    line = lambda papers=(), **more: {**sheet, "papers": list(papers), "syllabus_files": [{**bare, **more}]}  # noqa: E731
    play["stands"] = {"waiting": line(state="waiting"), "left": line(state="left"), "failed": line(state="failed", why="The file is locked."), "unreadable": line(state="unreadable"),
                      "scan": line(sheet["papers"], state="pictured", pages=2, more=0, pics=["0/p0", "0/p1"]), "words": line(state="read", blocks=markup.from_text("STAT 220\n\nTests 40%")),
                      "nothing": {**sheet, "papers": [], "syllabus": [], "syllabus_files": []}, "both": {**sheet, "syllabus": markup.from_text("Bring a notebook to every lab.")}}
    return play


# ------------------------------------------------------------ a syllabus's list, as it is written


def test_a_line_that_goes_on_to_say_what_each_of_several_is_worth_is_read():
    """The user's own case: a course whose PDF was fetched, and whose list was read as no list for the second shares in it."""
    assert shares("<ul><li>Field sketches 20% (10 of them, 2% each)</li><li>Rock tests 45% (3 tests, 15% each, one sheet of notes)</li><li>Map project 35%</li></ul>") == [("Field sketches", "20"), ("Rock tests", "45"), ("Map project", "35")]
    # Said in a line's first sentence, with more after it.
    assert shares("<p>Tests count for 60% of your grade. The rest of this page says how to get ready for them.</p><p>Homework is worth 40% of the grade.</p>") == [("Tests", "60"), ("Homework", "40")]
    # One way to work a part out is no part, and two shares with nothing to say which is the part's are neither.
    assert shares("<ul><li>Method 1: 60% from the project</li><li>Method 2: 40% from the tests</li></ul>") == []
    assert shares("<ul><li>Homework 60% now, 50% later</li><li>Tests 40%</li></ul>") == []


def test_a_part_said_more_closely_is_the_one_a_thing_is_in_and_a_common_word_names_a_part_only_by_itself():
    listed = parts(("Quizzes", 10), ("Reading quizzes", 5), ("Studio, in studio", 20), ("Studio assignments", 25), ("Assignments", 40))
    name = lambda title: (grading.part_for(title, listed) or {}).get("name")  # noqa: E731
    assert name("Reading quiz 4") == "Reading quizzes" and name("Quiz 4") == "Quizzes"  # it says all the other says, and more
    assert name("Studio assignments") == "Studio assignments" and name("Studio in studio") == "Studio, in studio"  # two that differ only by a common word: every word the same
    assert name("Assignments") == "Assignments" and name("Assignment 7") == "Assignments" and name("Something else") is None
    both = parts(("Laboratory", 50), ("Examinations", 50))
    assert grading.part_for("Lab 3", both)["name"] == "Laboratory" and grading.part_for("Exam 2", both)["name"] == "Examinations"  # two words for one thing
    # Named without the word for what is handed in; with any other word in the name, or a second part that says that name, it is none.
    sheets = parts(("Lab reports", 30), ("Discussion posts", 20), ("Exams", 50))
    said = lambda title, among=sheets: (grading.part_for(title, among) or {}).get("name")  # noqa: E731
    assert [said(title) for title in ("Labs", "Lab 3", "Lab 3: rust", "Lab 4 (long)", "Discussions", "Discussion 2 - rivers")] == ["Lab reports"] * 4 + ["Discussion posts"] * 2
    assert [said(title) for title in ("Lab quiz", "Lab safety survey", "Labour history", "Practice lab", "Lab 3 (optional)", "3")] == [None] * 6
    assert said("Labs", parts(("Lab reports", 30), ("Lab exam", 70))) is None and said("Homework", parts(("Homework projects", 30), ("Exams", 70))) is None and said("Exam 3", parts(("Final exam", 30), ("Labs", 70))) is None
    # A hyphened name's plural is that name.
    small = parts(("Warm-ups", 5), ("Check-ins", 5), ("Exams", 90))
    assert [said(title, small) for title in ("Warm-up 5", "Warm up 5", "Check-in 3", "Check in 3", "Warm-ups")] == ["Warm-ups", "Warm-ups", "Check-ins", "Check-ins", "Warm-ups"]
    # A sample of an exam is not the exam; and is one where the course itself has a part for them.
    assert grading.part_for("Practice exam 2", both) is None and grading.part_for("Sample lab report", both) is None
    assert grading.part_for("Practice problems 3", parts(("Practice problems", 10), ("Exams", 90)))["name"] == "Practice problems"
    assert grading.place("Mock exam", True, both, "", lambda one: "exam" in one.lower()) == ("", "")


def test_which_part_each_of_the_sites_own_is_goes_by_its_name_else_by_a_share_only_it_has():
    listed = parts(("Problem sets", 40), ("Lab notebooks", 15), ("Midterms", 25), ("Final exam", 20))
    group = lambda name, weight: {"name": name, "weight": weight}  # noqa: E731
    assert grading.groups_to(listed, [group("Assignments", 40), group("Labs", 15), group("Midterms", 25), group("Final exam", 20)]) == {
        "Assignments": "Problem sets", "Labs": "Lab notebooks", "Midterms": "Midterms", "Final exam": "Final exam"}
    # Two with one share, a share no part has, a part named already, a group that says it is beside the grade: never a guess.
    even = parts(("Essays", 30), ("Talks", 30), ("Exams", 40))
    assert grading.groups_to(even, [group("Assignments", 30), group("Exams", 40)]) == {"Exams": "Exams"}
    assert grading.groups_to(listed, [group("Assignments", 41), group("Work", 0)]) == {} and grading.groups_to(listed, [group("Assignments", 25), group("Midterms", 25)]) == {"Midterms": "Midterms"}
    assert grading.groups_to(listed, [group("Optional work", 40)]) == {} and grading.groups_to(listed, [group("Assignments", 15), group("Work", 15)]) == {}


# ------------------------------------------------------------ what a thing is called


def test_the_parts_are_the_users_own_then_the_syllabus_then_the_sites_and_nothing_where_none_lists_any():
    made = {"course": "THEA 130", "weighted": True, "groups": [{"name": "Journals", "weight": 60.0}, {"name": "Assignments", "weight": 40.0}], "shares": parts(("Journals", 50), ("Showcase", 50)), "from": "the syllabus"}
    assert labels.parts_of(made)["by"] == "syllabus" and [one["name"] for one in labels.parts_of(made)["parts"]] == ["Journals", "Showcase"]
    mine = labels.parts_of(made, parts(("Everything", 100)))
    assert mine["by"] == "you" and mine["parts"] == parts(("Everything", 100)) and mine["from"] == ""
    alone = labels.parts_of({**made, "shares": [], "from": ""})
    assert alone["by"] == "site" and alone["parts"] == [{"name": "Journals", "weight": "60"}, {"name": "Assignments", "weight": "40"}]
    # The site's own first name for a part says nothing of what is in it: with no weight it is no part to call a thing by.
    plain = labels.parts_of({**made, "weighted": False, "shares": []})
    assert [(one["name"], one["weight"]) for one in plain["parts"]] == [("Journals", "")]
    assert labels.parts_of({"course": "X", "weighted": False, "groups": [{"name": "Assignments", "weight": 0.0}], "shares": []}) is None and labels.parts_of({"course": "X"}) is None
    # Several ways to work the grade out: the first, so that a label doesn't change with the scores.
    several = {**made, "schemes": [{"name": "Scheme 1", "parts": parts(("Tests", 60), ("Labs", 40))}, {"name": "Scheme 2", "parts": parts(("Labs", 100))}]}
    assert [one["name"] for one in labels.parts_of(several)["parts"]] == ["Tests", "Labs"]


def test_parts_that_pick_among_the_same_scores_are_one_place_to_put_them():
    told = {"parts": [{"name": "Higher midterm", "weight": "30", "pick": "best", "count": 1, "of": "midterm"}, {"name": "Lower midterm", "weight": "15", "pick": "worst", "count": 1, "of": "midterm"}, {"name": "final", "weight": "55"}]}
    assert labels.listed(told) == [{"name": "Higher midterm", "label": "Midterm", "weight": "45"}, {"name": "final", "label": "Final", "weight": "55"}]


def test_another_places_copy_of_a_thing_is_told_by_the_sites_own_it_is_named_after():
    theirs = [{"title": "Field report 2", "sort": "hand_in", "group": "Reports"}, {"title": "Field report 3", "sort": "hand_in", "group": "Extra reports"}, {"title": "Midterm", "sort": "exam", "group": "Tests"}, {"title": "Notes", "sort": "hand_in", "group": "Notebooks"}]
    assert labels.kin("Field report 2: river (Fall)", "hand_in", theirs) == "Reports" and labels.kin("Field report 3", "hand_in", theirs) == "Extra reports"
    assert labels.kin("Field report", "hand_in", theirs) == ""  # it says less, and may be either
    assert labels.kin("Midterm", "exam", theirs) == "Tests" and labels.kin("Midterm review sheet", "hand_in", theirs) == ""  # work about an exam is not the exam
    assert labels.kin("Notes on rivers", "hand_in", theirs) == ""  # one word alone names nothing
    assert labels.kin("Unit 2 test corrections", "hand_in", [{"title": "Unit 2 test", "sort": "exam", "group": "Tests"}]) == ""
    assert labels.kin("Field report 2", "hand_in", [*theirs, {"title": "Field report 2", "sort": "hand_in", "group": "Makeups"}]) == ""  # kept in two parts


def test_a_list_calls_each_thing_by_its_syllabus_and_what_it_doesnt_list_is_the_users_to_say(tmp_path):
    mine = home_of(tmp_path, theatre(), say=False)
    assert called(mine) == {"Week 9, in your own words": "Rehearsal journals", "Two chairs, one letter": "Scene studies", "Light board": "Stagecraft checks", "Tongue twisters": "?", "Breathing": "?", "Mirrors": "?"}
    one = by_title(mine)["Light board"]
    assert one["part"] == {"name": "Stagecraft checks", "weight": "10", "by": "syllabus"} and one["no_draft"] is True  # what it is called is one thing, and that Noir drafts nothing of what is answered in the site's quiz tool another
    (told,) = mine.listing()["due"]["parts"]
    assert told["course"] == "THEA 130" and told["place"] == "Canvas" and told["by"] == "syllabus" and told["from"] == "the syllabus"
    assert told["parts"] == [{"name": "Rehearsal journals", "label": "Rehearsal journals", "weight": "25"}, {"name": "Scene studies", "label": "Scene studies", "weight": "30"},
                             {"name": "Stagecraft checks", "label": "Stagecraft checks", "weight": "10"}, {"name": "Showcase", "label": "Showcase", "weight": "35"}]


def test_with_no_syllabus_list_the_sites_own_parts_are_used_and_with_none_of_those_nothing_is_said(tmp_path):
    site = home_of(tmp_path / "site", theatre((*STAGE[:2], work(8, "Boots", "Assignments")), "<p>Bring the play.</p>"), say=False)
    assert called(site) == {"Week 9, in your own words": "Rehearsal journals", "Two chairs, one letter": "Scene studies", "Boots": "?"}
    assert by_title(site)["Week 9, in your own words"]["part"] == {"name": "Rehearsal journals", "weight": "", "by": "site"} and site.listing()["due"]["parts"][0]["by"] == "site"
    none = home_of(tmp_path / "none", theatre((work(8, "River walk test", "Assignments"),), "<p>Bring boots.</p>"), say=False)
    assert called(none) == {"River walk test": ""} and none.listing()["due"]["parts"] == []
    # What a course known only by its dates lists has none either.
    dates = Connections(practice=True, now=lambda: NOW)
    assert dates.connect("canvas", "feed", {"link": "https://canvas.practice.example/feeds/calendars/user_made.ics"})["ok"]
    assert dates.listing()["due"]["parts"] == [] and all("part" not in one and "unlisted" not in one for one in dates.listing()["due"]["items"])


# ------------------------------------------------------------ the user's word


def test_a_thing_is_put_by_its_sort_only_where_the_whole_grade_is_listed_and_a_quiz_never_is():
    whole = {"by": "syllabus", "parts": parts(("Journals", 40), ("Exams", 60)), "known": {}}
    where = lambda sort, told, group="": (labels.find("Curtain call", sort, group, told) or {}).get("name")  # noqa: E731
    assert where("hand_in", whole) == "Journals" and where("exam", whole) == "Exams"  # the one part that is not sat, and the one that is
    assert where("quiz", whole) is None and where("other", whole) is None  # by its name alone: which of them a quiz counts in is the user's to say
    # The site's own parts are only where it keeps things, and may leave some out: another place's thing is in none by its sort.
    site = {"by": "site", "parts": parts(("Journals", 0), ("Exams", 0)), "known": {"Journals": "Journals", "Exams": "Exams"}}
    assert where("hand_in", site) is None and where("hand_in", site, "Journals") == "Journals" and where("hand_in", site, "Old work") is None


def test_the_user_says_which_part_a_thing_is_for_several_at_once_and_can_take_it_back(tmp_path):
    mine = home_of(tmp_path, theatre(), say=False)
    done = mine.part_as([f"canvas:assignment:{n}" for n in (4, 5, 6)], "Rehearsal journals")
    assert done["ok"] and {called(mine)[title] for title in ("Tongue twisters", "Breathing", "Mirrors")} == {"Rehearsal journals"}
    assert by_title(mine)["Mirrors"]["part"] == {"name": "Rehearsal journals", "weight": "25", "by": "you"} and by_title(mine)["Light board"]["part"]["by"] == "syllabus"
    # In none of them: said as that, and asked about no more.
    assert mine.part_as("canvas:assignment:4", labels.NOT_GRADED)["ok"] and called(mine)["Tongue twisters"] == "-"
    assert mine.part_as(["canvas:assignment:4", "canvas:assignment:5"], "")["ok"] and called(mine)["Tongue twisters"] == called(mine)["Breathing"] == "?" and called(mine)["Mirrors"] == "Rehearsal journals"
    # A part the course doesn't list, a thing that isn't listed, nothing at all: refused, and nothing half done.
    before = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]
    for ids, part, why in ((["canvas:assignment:4"], "Midterms", NOT_A_PART), (["canvas:assignment:4", "canvas:assignment:99"], "Showcase", NOT_LISTED), ([], "Showcase", NOT_LISTED), ([7, None], "Showcase", NOT_LISTED)):
        told = mine.part_as(ids, part)
        assert told["ok"] is False and told["why"] == why and told["listing"]["due"]
    assert json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"] == before
    # Opened again it stands, and what a listing works out is kept nowhere.
    assert called(home_of(tmp_path, theatre(), say=False))["Mirrors"] == "Rehearsal journals"
    kept = (tmp_path / "connections.json").read_text(encoding="utf-8")
    assert '"unlisted"' not in kept and '"ungraded"' not in kept and '"part"' not in kept


def test_a_file_changed_by_hand_gives_a_thing_no_label_of_its_own(tmp_path):
    home_of(tmp_path, theatre(), say=False)
    path = tmp_path / "connections.json"
    file = json.loads(path.read_text(encoding="utf-8"))
    for one in file["connections"]["canvas"]["items"]:
        one.update(part={"name": "Made up", "weight": 5, "by": "x"}, ungraded=True, unlisted=7)
    file.setdefault("marks", {})["placed"] = {"canvas:assignment:1": "Nonsense", "canvas:assignment:2": ["x"], "canvas:assignment:3": ""}
    path.write_text(json.dumps(file), encoding="utf-8")
    again = Connections(path=path, keys=MemoryKeys(), get=feed_get(), now=lambda: NOW, helper=Helper(tmp_path / "school", registry=MemoryRegistry(), now=lambda: NOW, here=True, python="python"))  # opened, with nothing read again
    told = called(again)
    assert "Made up" not in told.values() and told["Two chairs, one letter"] == "Scene studies" and told["Tongue twisters"] == "?"
    assert told["Week 9, in your own words"] == "Nonsense"  # a part the user once chose that the course no longer lists stays what they called it, and counts nowhere
    assert again.course("canvas", "THEA 130")["ok"]


def test_what_part_a_thing_is_decides_how_it_is_taken_and_an_older_word_for_that_gives_way(tmp_path):
    listed = "<ul><li>Quizzes: 20%</li><li>Exams: 60%</li><li>Homework: 20%</li></ul>"
    mine = home_of(tmp_path, course(listed, (work(1, "Number 7", "Imported Assignments"), work(2, "Homework 3", "Homework"))), say=False)
    assert called(mine)["Number 7"] == "Homework"  # work to hand in, and the one part that is not sat
    assert mine.sort_as("canvas:assignment:1", "other")["ok"] and called(mine)["Number 7"] == "?"
    assert mine.part_as("canvas:assignment:1", "Exams")["ok"]
    row = by_title(mine)["Number 7"]
    assert row["part"]["name"] == "Exams" and row["sort"] == "exam" and "sorted" not in row  # among the exams by the student's word: Noir drafts nothing of it
    assert mine.part_as("canvas:assignment:1", "Homework")["ok"] and by_title(mine)["Number 7"]["sort"] == "hand_in"
    # What it is can still be said apart from the part it is in, and then that word stands.
    assert mine.sort_as("canvas:assignment:1", "quiz")["ok"] and by_title(mine)["Number 7"]["sort"] == "quiz" and by_title(mine)["Number 7"]["part"]["name"] == "Homework"


def test_what_a_thing_is_called_and_where_its_score_counts_are_one_answer(tmp_path):
    things = (work(1, "Week 1", "Rehearsal journals", days=-3, **SCORED(10)), work(2, "Two chairs", "Scene studies", days=-3, **SCORED(5)), work(4, "Tongue twisters", "Warm-ups", days=-3, **SCORED(1)))
    mine = home_of(tmp_path, theatre(things, enrollments=[{"type": "student", "computed_current_score": 53.3}]), say=False)
    grade = lambda: mine.course("canvas", "THEA 130")["grade"]  # noqa: E731
    where = lambda: {row["title"]: part["name"] for part in grade()["parts"] for row in part["rows"]}  # noqa: E731
    assert where() == {"Week 1": "Rehearsal journals", "Two chairs": "Scene studies"} and [row["title"] for row in grade()["unplaced"]] == ["Tongue twisters"]
    assert mine.part_as("canvas:assignment:4", "Rehearsal journals")["ok"] and where()["Tongue twisters"] == "Rehearsal journals" and grade()["unplaced"] == []
    # Said to be in no part of the grade: it is counted nowhere, and nobody is asked about it again.
    assert mine.part_as("canvas:assignment:4", labels.NOT_GRADED)["ok"]
    assert "Tongue twisters" not in where() and grade()["unplaced"] == [] and mine.listing()["due"]["standing"][0]["score"] == "53.3"
    # The other way round: a score moved on the course's page is what the lists then call the thing.
    assert mine.part_as("canvas:assignment:4", "")["ok"] and mine.place_score("canvas", "THEA 130", "canvas:assignment:4", "Showcase")["ok"] and called(mine)["Tongue twisters"] == "Showcase"


def test_a_course_with_nothing_graded_yet_still_shows_the_syllabus_own_parts(tmp_path):
    grade = home_of(tmp_path, theatre(), say=False).course("canvas", "THEA 130")["grade"]
    assert [(one["name"], one["weight"], one["count"]) for one in grade["parts"]] == [("Rehearsal journals", "25", 0), ("Scene studies", "30", 0), ("Stagecraft checks", "10", 0), ("Showcase", "35", 0)]
    assert grade["by"] == "syllabus" and grade["from"] == "the syllabus"


def test_a_site_that_weighs_the_syllabus_own_shares_under_other_names_is_told_by_the_syllabus_names(tmp_path):
    listed = "<ul><li>Problem sets 40%</li><li>Lab notebooks 15%</li><li>Midterms 25%</li><li>Final exam 20%</li></ul>"
    weights = {"Assignments": 40, "Labs": 15, "Midterms": 25, "Final exam": 20}
    things = (work(1, "Chains", "Assignments", days=-3, **SCORED(8)), work(2, "Weeks 1 to 3", "Labs"), work(3, "Midterm 1", "Midterms", days=-3, **SCORED(7)), work(4, "The last one", "Final exam"))
    made = course(listed, things, name="Organic Chemistry", code="CHEM 238", weighted=True)
    for group in made["groups"]:
        group["weight"] = weights[group["name"]]
    mine = home_of(tmp_path, made, say=False)
    assert called(mine) == {"Chains": "Problem sets", "Weeks 1 to 3": "Lab notebooks", "Midterm 1": "Midterms", "The last one": "Final exam"}
    grade = mine.course("canvas", "CHEM 238")["grade"]
    assert grade["same"] is True and [(one["name"], one.get("label")) for one in grade["parts"]] == [("Assignments", "Problem sets"), ("Labs", "Lab notebooks"), ("Midterms", "Midterms"), ("Final exam", "Final exam")]
    # Where one of them is weighed otherwise, they are not the same, and only the ones that agree are called so.
    made["groups"][1]["weight"], made["groups"][3]["weight"] = 10, 25
    other = home_of(tmp_path / "other", made, say=False).course("canvas", "CHEM 238")["grade"]
    assert other["same"] is False and "label" not in next(one for one in other["parts"] if one["name"] == "Labs")


def test_a_label_and_the_users_word_follow_a_thing_both_places_list(tmp_path):
    mine = home_of(tmp_path, theatre(), say=False)
    stamp = (NOW).astimezone().strftime("%b %d")  # any day: the paste is only here to give the row a second id
    assert mine.paste("gradescope", "THEA 130", f"Curtain call\tNo Submission\t{stamp} at 11:00PM\nTongue twisters 2: lips\tNo Submission\t{stamp} at 11:00PM", "canvas", keep=True)["ok"]
    assert called(mine)["Curtain call"] == "?"
    ident = by_title(mine)["Curtain call"]["id"]
    assert ident.startswith("gradescope:") and mine.part_as(ident, "Showcase")["ok"] and called(mine)["Curtain call"] == "Showcase"
    # Pasted again it is the same thing, and stays where it was put.
    assert mine.paste("gradescope", "THEA 130", f"Curtain call\tSubmitted\t{stamp} at 11:00PM", "canvas", keep=True)["ok"] and called(mine)["Curtain call"] == "Showcase"


# ------------------------------------------------------------ a syllabus that is a file


def handed_file(folder, path, course_id="1", ident="9", name="syllabus.pdf"):
    raw = Path(path).read_bytes()
    host = Host(folder, lambda message: None, clock=lambda: "2026-12-23T08:30:00Z")
    host.hear({"type": "file", "site": SITE, "course": course_id, "file": ident, "name": name, "mime": "application/pdf", "size": len(raw), "part": 0, "parts": 1, "data": base64.b64encode(raw).decode("ascii")})


LINK = f'<p><a class="instructure_file_link" href="{SITE}/courses/1/files/9/download">Syllabus</a></p>'
LAB = work(1, "Notebook, weeks 1 to 3", "Labs")


@pytest.mark.parametrize("where", ["its syllabus page", "a page of its own", "its materials"])
def test_a_syllabus_that_is_a_file_is_found_fetched_once_and_its_list_is_the_labels(tmp_path, where):
    more = {"its syllabus page": {"syllabus": LINK}, "a page of its own": {"syllabus": "", "pages": [{"title": "Start here", "url": "x", "front": True, "body": f'<p>Welcome.</p><p><a href="{SITE}/courses/1/files/9/download">CHEM 238 syllabus.pdf</a></p>'}]},
            "its materials": {"syllabus": "", "modules": [{"name": "Week 1", "items": [{"title": "Lecture 1 slides.pdf", "type": "File", "html_url": f"{SITE}/courses/1/modules/items/1", "file": "8"},
                                                                                        {"title": "Course syllabus.pdf", "type": "File", "html_url": f"{SITE}/courses/1/modules/items/2", "file": "9"}]}]}}[where]
    made = {**course("", (LAB,), name="Organic Chemistry", code="CHEM 238"), **more}
    mine = home_of(tmp_path, made, say=False)
    orders = json.loads((tmp_path / "school" / "orders.json").read_text(encoding="utf-8"))
    assert orders["files"] == [{"site": SITE, "course": "1", "file": "9"}]  # that one file, and none of the course's others
    assert called(mine) == {"Notebook, weeks 1 to 3": "Labs"} and mine.course("canvas", "CHEM 238")["syllabus_files"][0]["state"] == "waiting"  # until it is here, the site's own word
    handed_file(tmp_path / "school", PDF)
    mine.check("canvas")
    assert called(mine) == {"Notebook, weeks 1 to 3": "Lab notebooks"} and [one["name"] for one in mine.listing()["due"]["parts"][0]["parts"]] == ["Problem sets", "Lab notebooks", "Midterms", "Final exam"]
    # And it is shown: its pages as pictures, by names the page may ask for.
    sheet = mine.course("canvas", "CHEM 238")
    (file,) = sheet["syllabus_files"]
    assert file["state"] == "read" and file["pages"] == 2 and file["pics"] == ["0/p0", "0/p1"] and [Path(one["path"]).suffix for one in sheet["papers"]] == [".pdf"] and sheet["source"] == "canvas"
    pics = mine.course_pictures("canvas", "CHEM 238", ["0/p1"])
    assert pics["ok"] and len(pics["pics"]["0/p1"]) == 1 and pics["pics"]["0/p1"][0]["src"].startswith("data:image/png;base64,")


def test_only_that_courses_own_syllabus_is_ever_drawn(tmp_path):
    mine = home_of(tmp_path, {**course(LINK, (LAB, work(2, "Notebook, week 4", "Labs")), name="Organic Chemistry", code="CHEM 238")}, say=False)
    handed_file(tmp_path / "school", PDF)
    mine.check("canvas")
    assert mine.course_pictures("canvas", "CHEM 238", ["1/p0", "../p0", "x", 7, None, "0/p99", "0/../../x"])["pics"] == {"1/p0": [], "../p0": [], "x": [], "0/p99": [], "0/../../x": []}
    assert mine.course_pictures("canvas", "THEA 130", ["0/p0"]) == {"ok": False, "pics": {"0/p0": []}} and mine.course_pictures("nowhere", "CHEM 238", "0/p0")["ok"] is False
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"), connections=mine)
    assert bridge.course_pictures("canvas", "CHEM 238", ["0/p0"])["pics"]["0/p0"] and bridge.course_pictures("canvas", "CHEM 238", "0/p0")["pics"] == {}
    # The page's other new call: which part a thing is, for one or for several.
    assert bridge.part_thing(["canvas:assignment:1", "canvas:assignment:2"], "Midterms")["ok"] and called(mine) == {"Notebook, weeks 1 to 3": "Midterms", "Notebook, week 4": "Midterms"}
    assert bridge.part_thing("canvas:assignment:1")["ok"] and called(mine) == {"Notebook, weeks 1 to 3": "Lab notebooks", "Notebook, week 4": "Midterms"}


def test_a_syllabus_file_says_how_it_stands_and_one_with_no_pages_to_draw_is_shown_by_its_words(tmp_path):
    words = tmp_path / "words.txt"
    words.write_text("STAT 220\n\nHomework 60%\nTests 40%\n", encoding="utf-8")
    base = {"site": SITE, "read": "2026-12-23T08:00:00Z", "kind": "canvas", "version": 1}
    linked = course(LINK.replace("files/9/", "files/9/").replace(">Syllabus<", ">Syllabus.txt<"), (LAB,), name="Statistics", code="STAT 220")
    told = lambda made, got: canvas_whole.course_sheet({**base, "courses": [made]}, "STAT 220", got=got)  # noqa: E731
    (read,) = told(linked, {"1/9": {"path": str(words), "name": "Syllabus.txt", "when": "x"}})["syllabus_files"]
    assert read["state"] == "read" and "pics" not in read and "Tests 40%" in json.dumps(read["blocks"]) and told(linked, {"1/9": {"path": str(words), "name": "Syllabus.txt"}})["shares"] == [{"name": "Homework", "weight": "60"}, {"name": "Tests", "weight": "40"}]
    (failed,) = told(linked, {"1/9": {"failed": "The file is locked.", "when": "x"}})["syllabus_files"]
    assert failed["state"] == "failed" and failed["why"] == "The file is locked."
    # Its page says how the grade is made up, so the file it also links to was never asked for: said as that, and not as on its way.
    said = course(LINK + "<ul><li>Homework 60%</li><li>Tests 40%</li></ul><p>Everything else, the reading list and the calendar among it, is in the file above, which is worth printing out and bringing to the first meeting with you, since we go through all of it together there.</p>", (LAB,), name="Statistics", code="STAT 220")
    assert canvas_whole.wanted_files({**base, "courses": [said]}, NOW, {}) == []
    (left,) = told(said, {})["syllabus_files"]
    assert left["state"] == "left"
    # A file that is not the syllabus and was only looked in is named, and not shown as one.
    other = course(f'<p>Read the {"very " * 45}long story of this course, and <a href="{SITE}/courses/1/files/9/download">this handout</a>.</p>', (LAB,), name="Statistics", code="STAT 220")
    (handout,) = told(other, {"1/9": {"path": str(PDF), "name": "handout.pdf", "when": "x"}})["syllabus_files"]
    assert handout["name"] == "handout.pdf" and "pics" not in handout and "blocks" not in handout and told(other, {"1/9": {"path": str(PDF), "name": "handout.pdf"}})["papers"] == []


def test_a_courses_other_files_are_never_fetched_for_a_syllabus(tmp_path):
    items = [{"title": title, "type": "File", "html_url": f"{SITE}/x", "file": str(at)} for at, title in enumerate(("Lecture 1.pdf", "Reading list.pdf", "Homework 1.pdf"), 1)]
    made = {**course("", (LAB,)), "modules": [{"name": "Week 1", "items": items}], "pages": [{"title": "Home", "url": "h", "front": True, "body": f'<a href="{SITE}/courses/1/files/5/download">Week 1 slides</a>'}]}
    handed = {"site": SITE, "read": "2026-12-23T08:00:00Z", "kind": "canvas", "version": 1, "courses": [made]}
    assert canvas_whole.wanted_files(handed, NOW, {}) == [] and canvas_whole.course_sheet(handed, "PHYS 151")["syllabus_files"] == []
    # An address that is no file of the course's, and a number that is none, are passed by.
    made["modules"][0]["items"] = [{"title": "Syllabus", "type": "ExternalUrl", "file": "3"}, {"title": "Syllabus", "type": "File", "file": "../x"}, {"title": "Syllabus", "type": "File"}, "x"]
    assert canvas_whole.wanted_files(handed, NOW, {}) == []


def test_the_term_a_course_is_of_keeps_two_of_one_name_apart(tmp_path):
    made = shape.makeup_lines([{"course": "THEA 130", "term": "Spring 2026", "weighted": False, "groups": [], "shares": parts(("Old journals", 100)), "from": "the syllabus"}])
    assert made[0]["term"] == "Spring 2026"
    mine = home_of(tmp_path, theatre(term="Fall 2026"), say=False)
    mine._state["canvas"]["makeup"] = [*made, *mine._state["canvas"]["makeup"]]
    assert called(mine)["Week 9, in your own words"] == "Rehearsal journals"  # by this term's syllabus, not last spring's


def test_the_practice_runs_sample_syllabus_is_made_up_and_read():
    sheet = paper.read(str(PDF))
    assert sheet["pages"] == 2 and "made up" in sheet["text"].lower() if isinstance(sheet["text"], str) else True
    mine = Connections(practice=True, now=lambda: NOW)
    assert mine.connect("canvas", "browser", {"agreed": True})["ok"]
    told = next(one for one in mine.listing()["due"]["parts"] if one["course"] == "CHEM 238")
    assert [(one["label"], one["weight"]) for one in told["parts"]] == [("Problem sets", "40"), ("Lab notebooks", "15"), ("Midterms", "25"), ("Final exam", "20")] and told["from"] == "CHEM 238 syllabus.pdf"
    assert mine.course_pictures("canvas", "CHEM 238", ["0/p0"])["pics"]["0/p0"]
    assert SHIPPED == "0.8.0"  # the helper hands over which file a course's material is since 0.7.0
