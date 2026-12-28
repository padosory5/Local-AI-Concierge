"""A course the user hid (27 December 2026): an advising page their course site lists as a class, with a grade, is theirs to take off the lists
with one press and to bring back with another. Played on the made-up course site of a practice run, read by a real `Connections`; the page's
own scripts are played with Node by workspace_hide.js on the listings that `Connections` made. Nothing real is reached."""
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from concierge import notices
from concierge.connections import CATALOG, Connections, canvas_whole, hiding, terms
from concierge.connections.shape import moment
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_lectures import BIO, quiet, student  # noqa: F401  (fixtures)
from tests.test_panopto import port  # noqa: F401  (a fixture)
from tests.test_papers import Store
from tests.test_gradescope_check import Home, canvas_state, on_canvas
from tests.test_terms import NOW, read_whole
from tests.test_websites import Clock, agreed, home as with_sites, the_web

NOW_TERM, BEFORE = (terms.key_of(name) for name in terms.practice_names(NOW))


def courses_in(due, *names):
    return sorted({row["course"] for name in names or ("items", "undated", "rest", "standing") for row in due[name] if row.get("course")})


def kept(tmp_path):
    return json.loads((tmp_path / "connections.json").read_text(encoding="utf-8")).get("marks", {})


# ---------------------------------------------------------------- the user's word


def test_a_hidden_course_is_on_none_of_the_lists_and_one_press_brings_all_of_it_back(tmp_path):
    mine = read_whole(tmp_path)
    before = mine.listing()
    done = mine.hide_course("BIO 201")
    due = done["listing"]["due"]
    assert done["ok"] and "BIO 201" in courses_in(before["due"]) and "BIO 201" not in courses_in(due)
    assert due["away"] == [{"course": "BIO 201", "past": ""}] and "away" not in before["due"]  # a listing with nothing hidden is as it always was
    assert courses_in(due) == [name for name in courses_in(before["due"]) if name != "BIO 201"]  # and nothing else went with it
    assert [term["key"] for term in due["terms"]] == [term["key"] for term in before["due"]["terms"]]
    assert kept(tmp_path)["away"] == [{"course": "BIO 201", "terms": [NOW_TERM], "when": moment(NOW)}]
    # After a restart, however the place writes its name; and taken back, not a trace of it.
    again = read_whole(tmp_path)
    assert "BIO 201" not in courses_in(again.listing()["due"])
    back = again.hide_course("bio201", "", False)
    assert back["ok"] and courses_in(back["listing"]["due"]) == courses_in(before["due"]) and "away" not in back["listing"]["due"] and not kept(tmp_path).get("away")


def test_only_a_course_that_is_listed_can_be_hidden_and_the_user_is_told_why_not(tmp_path):
    mine = read_whole(tmp_path)
    for name, past in (("NURS 210", ""), ("", ""), (None, ""), ("BIO 201", BEFORE)):  # none of that name, no name at all, and none of it in that term
        done = mine.hide_course(name, past)
        assert not done["ok"] and done["why"] == hiding.NOT_THERE and "away" not in done["listing"]["due"]
    assert "away" not in kept(tmp_path)


def test_one_of_a_term_that_is_over_is_hidden_there_and_the_same_course_taken_again_is_not(tmp_path):
    def twice(made):
        old = next(one for one in made["courses"] if one["code"] == "CHEM 142")
        old.update(code="BIO 201", name="Cells, the first time")

    mine = read_whole(tmp_path, change=twice)
    stands = lambda due: [(line["course"], line.get("past", "")) for line in due["standing"] if line["course"] == "BIO 201"]  # noqa: E731
    assert sorted(stands(mine.listing()["due"])) == [("BIO 201", ""), ("BIO 201", BEFORE)]
    due = mine.hide_course("BIO 201", BEFORE)["listing"]["due"]
    assert stands(due) == [("BIO 201", "")] and due["away"] == [{"course": "BIO 201", "past": BEFORE}] and "BIO 201" in courses_in(due, "items")
    assert BEFORE in [term["key"] for term in due["terms"]]  # its term can still be chosen, or there would be no way back to it
    # Both hidden, then each back by itself.
    due = mine.hide_course("BIO 201")["listing"]["due"]
    assert stands(due) == [] and due["away"] == [{"course": "BIO 201", "past": ""}, {"course": "BIO 201", "past": BEFORE}]
    assert stands(mine.hide_course("BIO 201", BEFORE, False)["listing"]["due"]) == [("BIO 201", BEFORE)]
    assert sorted(stands(mine.hide_course("BIO 201", "", False)["listing"]["due"])) == [("BIO 201", ""), ("BIO 201", BEFORE)]


@pytest.mark.parametrize("said, row, hidden", [
    (["2026-fall"], {"term": "Autumn 2026"}, True), (["2026-fall"], {"term": "Winter 2027"}, False), (["2024-spring"], {"past": "2024-spring"}, True), (["2024-spring"], {"past": "2026-spring"}, False),
    # A row whose place names no term (a calendar's) is of the term that is now: a course hidden in it, and not one hidden years ago.
    (["2026-fall"], {}, True), (["2024-spring"], {}, False), (["2024-spring", "2026-fall"], {}, True),
    ([], {"term": "Winter 2027"}, True), ([], {}, True)])  # hidden while no place named a term for it: there is none to hold it to
def test_a_word_is_held_to_the_terms_it_was_said_in(said, row, hidden):
    rules = [{"course": "BIO 201", "terms": said, "when": ""}]
    assert bool(hiding.hides(rules, {"course": "bio 201", **row}, {"2024-spring"})) is hidden
    assert not hiding.hides(rules, {"course": "BIO 202", **row}, set()) and not hiding.hides(rules, {"course": "", **row}, set()) and not hiding.hides(rules, row, set())


def test_a_file_changed_by_hand_stops_nothing_and_no_more_is_kept_than_there_is_room_for(tmp_path, monkeypatch):
    mine = read_whole(tmp_path)
    mine.hide_course("BIO 201")
    path = tmp_path / "connections.json"
    told = json.loads(path.read_text(encoding="utf-8"))
    good = told["marks"]["away"][0]
    for odd in ([good, 3, None, {"course": 4, "terms": []}, {"course": " ", "terms": []}, {"course": "MATH 240"}, {"course": "MATH 240", "terms": "all"}], [{**good, "when": 9, "terms": [*good["terms"], 5, ""]}], "BIO 201", {"BIO 201": True}):
        path.write_text(json.dumps({**told, "marks": {**told["marks"], "away": odd}}), encoding="utf-8")
        due = Connections(path=path, now=lambda: NOW, practice=False, keys=mine._keys, helper=mine._helper).listing()["due"]
        assert ("BIO 201" in courses_in(due)) is (not isinstance(odd, list)) and "MATH 240" in courses_in(due)
    monkeypatch.setattr(hiding, "MAX_HIDDEN", 2)
    fresh = read_whole(tmp_path / "other")
    for name in ("BIO 201", "MATH 240", "ENGL 110"):
        fresh.hide_course(name)
    assert [one["course"] for one in kept(tmp_path / "other")["away"]] == ["MATH 240", "ENGL 110"]  # the oldest goes first
    assert len(hiding.sound([{**good, "course": f"BIO {n}"} for n in range(5)])) == 2


def test_what_a_file_holds_is_taken_only_as_it_was_written():
    good = {"course": "BIO 201", "terms": ["2026-fall"], "when": "2026-12-23T09:00:00Z"}
    assert hiding.sound([good, {**good, "terms": [5, "", "2026-fall"], "when": 9}, {**good, "course": 4}, {**good, "terms": None}, None]) == [good, {**good, "when": ""}]
    assert hiding.sound(5) == hiding.sound(None) == hiding.sound("BIO 201") == []
    assert not hiding.hides([{"course": " ", "terms": [], "when": ""}], {"course": ""}, set())  # a word about no course hides nothing of no course


def test_what_is_kept_is_the_name_and_the_terms_it_is_listed_under():
    due = {"items": [{"course": "BIO 201", "term": "Autumn 2026"}, {"course": "bio201"}, {"course": ""}], "undated": [], "rest": [{"course": "BIO 201", "past": "2024-spring"}], "standing": []}
    assert hiding.named(due, "BIO 201") == {"course": "BIO 201", "terms": ["2026-fall"]} and hiding.named(due, "BIO 201", "2024-spring") == {"course": "BIO 201", "terms": ["2024-spring"]}
    assert hiding.named(due, "") is None and hiding.named(due, "MATH 240") is None


def test_hidden_twice_it_is_kept_once_and_with_none_hidden_the_file_says_nothing_of_it(tmp_path):
    mine = read_whole(tmp_path)
    mine.hide_course("BIO 201"), mine.hide_course("BIO 201")
    assert len(kept(tmp_path)["away"]) == 1
    mine.hide_course("BIO 201", "", False)
    mine.mark(next(one["id"] for one in mine.listing()["due"]["items"] if one["course"] == "MATH 240"), True)
    assert kept(tmp_path)["done"] and "away" not in kept(tmp_path)


def test_a_course_hidden_in_an_old_term_leaves_what_a_calendar_lists_of_it_now_and_one_gone_from_its_place_is_said_no_more(tmp_path):
    mine = read_whole(tmp_path)
    mine._state["canvas"]["items"].append({**{name: value for name, value in mine._state["canvas"]["items"][0].items() if name != "term"}, "id": "canvas:feed:now", "title": "Reading for Monday", "course": "CHEM 142", "due": "2026-12-28T17:00:00Z"})
    due = mine.hide_course("CHEM 142", BEFORE)["listing"]["due"]
    assert "Reading for Monday" in [one["title"] for one in due["items"]] and due["away"] == [{"course": "CHEM 142", "past": BEFORE}]
    mine._state["canvas"]["standing"] = [line for line in mine._state["canvas"]["standing"] if line["course"] != "CHEM 142"]
    assert "away" not in mine.listing()["due"]


# ---------------------------------------------------------------- what goes with it


def test_nothing_of_a_hidden_course_is_told_of_in_a_notice(tmp_path):
    mine = read_whole(tmp_path)
    for one in mine._state["canvas"]["items"]:
        one["first"] = moment(NOW)
    of = lambda: {each["course"] for each in notices.news(mine.listing(), NOW)}  # noqa: E731
    before = of()
    mine.hide_course("BIO 201")
    assert "BIO 201" in before and of() == before - {"BIO 201"}


def test_its_class_that_repeats_is_offered_for_hiding_no_more(tmp_path):
    due = {"items": [], "undated": [], "rest": [], "standing": [{"course": "BIO 201", "term": "Autumn 2026"}, {"course": "MATH 240", "term": "Autumn 2026"}],
           "repeats": [{"course": "BIO 201", "title": "Lecture"}, {"course": "MATH 240", "title": "Lecture"}], "hidden": [{"course": "BIO 201", "title": "Lab"}, {"course": "MATH 240", "title": "Lab"}], "terms": []}
    got = hiding.without(due, [{"course": "BIO 201", "terms": ["2026-fall"], "when": ""}], set())
    assert [one["course"] for name in ("standing", "repeats", "hidden") for one in got[name]] == ["MATH 240"] * 3
    assert hiding.without(due, [], set()) is due


def test_work_of_a_hidden_course_holds_no_term_open(tmp_path):
    """A term is not over while its work is still to come. An advising page's reminder in January is no such work once its page is hidden."""
    late = datetime(2026, 12, 26, 9, 0, tzinfo=timezone.utc)

    def over(made):
        for course in made["courses"]:
            if course["term"] == terms.practice_names(NOW)[0]:
                course["term_end"] = "2026-12-24T08:00:00Z"
                for group in course["groups"]:
                    group["assignments"] = [] if course["code"] != "BIO 201" else [{**group["assignments"][0], "due_at": "2026-12-30T23:59:00Z", "submission": {"workflow_state": "unsubmitted"}}]

    mine = read_whole(tmp_path, now=late, change=over)
    current = lambda due: next((term["key"] for term in due["terms"] if term["current"]), "")  # noqa: E731
    assert current(mine.listing()["due"]) == NOW_TERM and "between" not in mine.listing()["due"]
    assert mine.hide_course("BIO 201")["listing"]["due"]["between"]["over"]["key"] == NOW_TERM
    # Nor what another place lists of it, under that place's own name for the course.
    mine._state["gradescope"] = {**mine._state["canvas"], "way": "check", "items": [{**mine._state["canvas"]["items"][0], "id": "gradescope:cells:reminder", "source": "gradescope", "title": "Reminder", "course": "Cells", "own": "7", "due": "2026-12-31T20:00:00Z"}],
                                 "loose": [], "standing": [], "makeup": [], "terms": [], "courses": [{"id": "7", "name": "Cells", "full": "", "term": terms.practice_names(NOW)[0]}], "goes": {"7": {"course": "BIO 201", "of": "canvas"}}}
    assert mine.listing()["due"]["between"]["over"]["key"] == NOW_TERM


def test_no_file_of_a_hidden_course_is_opened_at_its_site(tmp_path):
    handed, _ = canvas_whole.practice(NOW)
    wanted = lambda apart=None: {one["course"] for one in canvas_whole.wanted_files(handed, NOW, {}, apart)}  # noqa: E731
    assert wanted() == {"1", "5"} and wanted(lambda course, term="": course == "BIO 201") == {"5"} and wanted(lambda course, term="": course == "CHEM 238") == {"1"}
    said = []
    wanted(lambda course, term="": said.append((course, term)))
    assert ("BIO 201", terms.practice_names(NOW)[0]) in said
    mine = read_whole(tmp_path)
    mine.hide_course("BIO 201")
    reach = mine._reading_of("canvas")[2]
    assert {one["course"] for one in CATALOG["canvas"].wants("browser", reach)} == {"5"}
    assert reach.apart("BIO 201") and reach.apart("BIO 201", terms.practice_names(NOW)[0]) and not reach.apart("MATH 240") and not reach.apart("BIO 201", "Autumn 2031")


def test_a_pdf_of_a_hidden_course_is_not_brought_in(tmp_path):
    home = Home(tmp_path, Store(), state=canvas_state(on_canvas("Essay", 3, course="BIO 201 A")))  # which the made-up Gradescope calls "BIO 201"
    home.site.files.clear()  # its store refuses it at first, so it is asked for again at each check
    home.sign_in()
    asked = len(home.site.fetched)
    assert asked and home.here.hide_course("BIO 201 A")["ok"]
    home.later()
    home.here.check()
    assert len(home.site.fetched) == asked
    home.here.hide_course("BIO 201 A", "", False)
    home.later()
    home.here.check()
    assert len(home.site.fetched) > asked


def test_its_lectures_are_looked_for_no_more_and_none_of_them_is_news(student):  # noqa: F811
    student.door.record(BIO, "Lecture 1")
    student.sign_in()
    follow = lambda: next(one for one in student.state()["follows"] if one["course"] == "BIO 201")  # noqa: E731
    student.door.record(BIO, "Lecture 2")
    student.look()
    assert [one["name"] for one in follow()["fresh"]] == ["Lecture 2"]
    student.here.hide_course("BIO 201")
    student.door.record(BIO, "Lecture 3")
    asked = len(student.door.asked)
    student.look()
    assert follow()["fresh"] == [] and follow()["count"] == 2 and not any(BIO in one["url"] for one in student.door.asked[asked:])
    assert "BIO 201" not in {one["name"] for one in student.here._studied()} and "MATH 240" in {one["name"] for one in student.here._studied()}
    student.here.hide_course("BIO 201", "", False)
    student.look()
    assert follow()["count"] == 3


def test_its_own_website_is_asked_no_more_offered_no_more_and_can_still_be_stopped(tmp_path):
    clock = Clock()
    mine = agreed(tmp_path / "a", clock=clock)
    site = lambda: mine.listing()["sites"]  # noqa: E731
    (one,) = [one for one in site()["sites"] if one["course"] == "MATH 240"]
    assert one["things"] and mine.hide_course("MATH 240")["ok"]
    (one,) = [one for one in site()["sites"] if one["course"] == "MATH 240"]
    assert one["things"] == [] and one["differs"] == [] and one["key"]  # nothing waits to be looked over, and it is still where it can be stopped
    before = one["checked"]
    clock.on(days=2)
    mine.read_sites()
    assert mine._sites()[one["key"]]["checked"] == before
    mine.read_sites(True)  # asked for by the user, it is read
    assert mine._sites()[one["key"]]["checked"] != before
    other = with_sites(tmp_path / "b", the_web())
    offered = [one["course"] for one in other.listing()["sites"]["offered"]]
    assert "MATH 240" in offered and "MATH 240" not in [one["course"] for one in other.hide_course("MATH 240")["listing"]["sites"]["offered"]]
    shut = {"offered": [], "shut": [{"course": "BIO 201"}, {"course": "MATH 240"}], "sites": []}
    assert hiding.sites_without(shut, [{"course": "BIO 201", "terms": [], "when": ""}], set())["shut"] == [{"course": "MATH 240"}] and hiding.sites_without(shut, [], set()) is shut


def test_the_windows_call_hides_a_course(tmp_path):
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"))
    bridge._connections = read_whole(tmp_path)
    assert bridge.hide_course("BIO 201")["listing"]["due"]["away"] == [{"course": "BIO 201", "past": ""}]
    assert "away" not in bridge.hide_course("BIO 201", "", 0)["listing"]["due"]


# ---------------------------------------------------------------- the window


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    node = shutil.which("node")
    if not node:
        pytest.skip("the page's scripts are played with Node, which isn't installed here")
    mine = Connections(practice=True)
    assert mine.connect("canvas", "browser", {"agreed": True})["ok"]
    whole = mine.listing()
    before = next(line["past"] for line in whole["due"]["standing"] if line.get("past"))
    sheets = {f"{name}|{past}": mine.course("canvas", name, past) for name, past in (("BIO 201", ""), ("ENGL 110", ""), ("CHEM 142", before))}
    asked = [("BIO 201", "", True), ("CHEM 142", before, True), ("CHEM 142", before, False), ("BIO 201", "", False)]
    hides = {"|".join((name, past, str(on).lower())): mine.hide_course(name, past, on)["listing"] for name, past, on in asked}
    everything = Connections(practice=True)
    everything.connect("canvas", "browser", {"agreed": True})
    for name in ("BIO 201", "MATH 240", "ENGL 110", "CHEM 238"):
        everything.hide_course(name)
    play = tmp_path_factory.mktemp("hide") / "play.json"
    play.write_text(json.dumps({"whole": whole, "past": before, "pastName": terms.practice_names(datetime.now(timezone.utc))[1], "sheets": sheets, "hides": hides, "all": everything.listing(), "now": moment(datetime.now(timezone.utc))}), encoding="utf-8")
    done = subprocess.run([node, str(Path(__file__).with_name("workspace_hide.js")), str(play)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_a_courses_own_page_hides_it_and_says_first_what_leaves_home_with_it(played):
    ask, done = played["ask"], played["done"]
    assert "Hide this course" in played["page"]
    assert ask["title"] == "Hide BIO 201?" and ask["yes"] == "Hide it" and ask["text"].startswith(f"{ask['todo']} things to do in it leave Home too, and Noir won't tell you of new ones.") and ask["todo"] > 1
    assert played["no"] == {"calls": [], "page": True}  # a no changes nothing, and leaves the course open
    assert done["calls"] == [["BIO 201", "", True]] and done["toasts"] == ["BIO 201 is hidden. It's at the end of the list, under Hidden."]
    assert "BIO 201" not in done["courses"] and done["hidden"] == ["Hidden1"] and done["away"] == [] and not done["page"]  # folded, and the page back on the list


def test_home_says_nothing_more_of_it(played):
    before, after = played["homeBefore"], played["home"]
    assert any("BIO 201" in row for row in before["rows"]) and not any("BIO 201" in one for part in after.values() for one in part)
    assert any("BIO 201" in one for one in before["stands"]) and any("ENGL 110" in one for one in after["stands"])
    assert sorted(before["needs"]) == ["BIO 201: read its rule on AI with Noir", "Draft: Lab report 3", "ENGL 110: read its rule on AI with Noir", "Tidy my notes"]
    assert sorted(after["needs"]) == ["ENGL 110: read its rule on AI with Noir", "Tidy my notes"]
    assert before["rules"] == ["BIO 201", "ENGL 110"] and after["rules"] == ["ENGL 110"]
    assert "BIO 201" in played["spacesBefore"] and "BIO 201" not in played["spaces"]  # nor is a Space offered for it


def test_it_is_shown_again_from_the_end_of_the_list(played):
    assert played["opened"] == {"away": ["BIO 201Show again"], "filtered": 0}  # a filter is for things: the line stands in the whole list alone
    assert played["back"]["calls"][-1] == ["BIO 201", "", False] and "BIO 201" in played["back"]["courses"] and played["back"]["hidden"] == []


def test_one_of_an_old_quarter_is_hidden_and_found_again_in_that_quarter(played):
    old = played["old"]
    assert old["asked"] == 0  # nothing of it is to do: no question first
    assert old["calls"] == [["CHEM 142", played["past"], True]] and old["courses"] == [] and old["quiet"] == ["You hid every course listed here."]
    assert old["term"] == played["pastName"] and old["hidden"] == ["Hidden1"] and old["now"]["hidden"] == [] and old["is"] == [False, True]  # under its own quarter, and not under this one's
    assert old["back"]["calls"][-1] == ["CHEM 142", played["past"], False] and old["back"]["courses"] == ["CHEM 142"]


def test_with_every_course_hidden_the_page_says_so_and_a_no_from_the_apps_side_is_told(played):
    assert played["all"] == {"courses": [], "quiet": ["You hid every course listed here."], "hidden": ["Hidden4"]}
    assert played["refused"] == {"toasts": ["That course isn't listed any more."], "page": True}
    assert played["unread"] == ["Open Connections", "Hide this course"]  # a course known by its dates alone has it too


def test_the_page_says_one_thing_as_one(played):
    assert played["one"].startswith("1 thing to do in it leaves Home too,")
