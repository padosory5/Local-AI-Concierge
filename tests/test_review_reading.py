"""What a review by fresh readers found in how a course site is read and what is kept of it (26 December 2026). Each test
failed on the code as it was. Everything is made up: no site is reached, no browser started, nothing of this computer's touched."""

import dataclasses
import json
import time
from datetime import timedelta
from pathlib import Path

import pytest

import concierge.connections as connections
from concierge.browser import Helper, MemoryRegistry, host as hosting, own
from concierge.browser.host import Host, site_dir
from concierge.connections import CATALOG, Connections, MemoryKeys, canvas, canvas_whole, finding, markup, questions
from concierge.connections.shape import ConnectionProblem
from tests.test_browser_helper import COURSES, LISTS, NOW, SITE, work
from tests.test_connections import LINK, feed_get

from tests.test_gradescope_check import Home, course_page, stamp
from tests.test_own_browser import WHOLE, World, browser, connect, home, paths, place, reading, settled, sign_in, until

LATER = NOW + timedelta(minutes=31)


def due(mine):
    return {one["title"]: one for one in mine.listing()["due"]["items"]}


def read_again(mine, clock, minutes=31):
    clock[0] = clock[0] + timedelta(minutes=minutes)
    assert mine._own.turn() is True
    mine.check("canvas")


# ------------------------------------------------------------ one way in at a time


def test_changing_the_way_in_ends_the_reading_by_noirs_own_browser_and_forgets_its_sign_in(tmp_path):
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    asked = len(world.canvas.asked)
    assert mine.connect("canvas", "feed", {"link": LINK})["ok"] is True
    clock[0] = LATER
    assert mine._own.turn() is False and len(world.canvas.asked) == asked  # nobody reads with their sign-in any more
    assert not (tmp_path / "own").exists()  # and the sign-in itself is gone
    mine.disconnect("canvas")
    assert mine._own.turn() is False and len(world.canvas.asked) == asked


def test_disconnecting_ends_every_way_a_place_was_ever_read_by(tmp_path):
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    mine._state["canvas"]["way"] = "feed"  # as a change of way left it before this was put right
    mine.disconnect("canvas")
    clock[0] = LATER
    assert not (tmp_path / "own").exists() and mine._own.turn() is False


def test_the_helper_is_no_longer_named_to_the_browsers_once_noir_reads_another_way(tmp_path):
    world, clock = World(), [NOW]
    aid = Helper(tmp_path / "school", registry=MemoryRegistry(), now=lambda: clock[0], here=True, python="python.exe")
    mine = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=feed_get(), now=lambda: clock[0], own=browser(tmp_path, world, clock), helper=aid)
    assert mine.connect("canvas", "browser", {"agreed": True})["ok"] is True and aid.is_set_up()
    connect(mine, world)
    assert place(mine)["state"]["way"] == "own" and not aid.is_set_up()


def test_where_the_helper_still_puts_answers_in_a_change_of_way_leaves_it_that_and_no_reading(tmp_path):
    world, clock = World(), [NOW]
    aid = Helper(tmp_path / "school", registry=MemoryRegistry(), now=lambda: clock[0], here=True, python="python.exe")
    mine = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=feed_get(), now=lambda: clock[0], own=browser(tmp_path, world, clock), helper=aid)
    mine.connect("canvas", "browser", {"agreed": True})
    mine.let_fill(True)
    connect(mine, world)
    assert aid.is_set_up() and Host(aid.folder, lambda message: None).orders()["reads"] is False


@pytest.mark.parametrize("now", ["feed", "browser"])
def test_whichever_way_is_taken_in_its_place_noirs_own_browser_is_ended(tmp_path, now):
    mine, world, _, _ = home(tmp_path)
    connect(mine, world)
    assert mine.connect("canvas", now, {"link": LINK} if now == "feed" else {"agreed": True})["ok"]
    assert not (tmp_path / "own").exists()


def test_a_reader_left_behind_by_an_earlier_noir_is_ended_as_noir_opens(tmp_path):
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    kept = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    kept["connections"]["canvas"]["way"] = "feed"  # changed for another way before the browser was ended with it
    (tmp_path / "connections.json").write_text(json.dumps(kept), encoding="utf-8")
    again = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=feed_get(), now=lambda: clock[0], own=mine._own)
    again.watch(lambda listing: None)
    try:
        until(lambda: not (tmp_path / "own").exists())
    finally:
        again.stop()


@pytest.mark.parametrize("written, fine", [("2026-12-28T10:00:00Z", True), ("0026-12-28T10:00:00Z", False), ("2026-12-28", True), ("0001-01-01", False), ("9999-12-31T23:59:59Z", False)])
def test_a_year_typed_wrong_is_no_date(written, fine):
    assert (canvas._when(written) is not None) is fine
    feed = written.replace("-", "").replace(":", "")
    assert (canvas._feed_when(feed, {"VALUE": "DATE"} if len(feed) == 8 else {}) is not None) is fine


def test_one_thing_with_an_impossible_date_stops_no_list(tmp_path):
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    real = canvas.DECLARATION.read
    odd = {**next(iter(mine.listing()["due"]["items"])), "id": "canvas:odd", "title": "Odd", "due": "0026-01-01T00:00:00Z"}
    place_ = CATALOG["canvas"]
    CATALOG["canvas"] = dataclasses.replace(place_, read=lambda *told: (lambda got: {**got, "items": [*got["items"], odd]})(real(*told)))
    try:
        mine.check("canvas")
    finally:
        CATALOG["canvas"] = place_
    titles = [one["title"] for one in mine.listing()["due"]["items"]]
    assert titles and "Odd" not in titles and not place(mine)["state"]["error"]


def test_a_reading_that_can_not_be_made_sense_of_is_read_once_and_not_every_few_seconds(tmp_path, monkeypatch):
    monkeypatch.setattr(connections, "HELPER_LOOK_SECONDS", 0.01)
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    marks, reads = [1], []
    mine._own.changed = lambda: marks[0]
    mine.watch(lambda listing: None)
    try:
        time.sleep(0.1)
        mine.check = lambda key, *a, **k: reads.append(key) or (_ for _ in ()).throw(ValueError("no sense"))
        marks[0] = 2
        until(lambda: reads)
        time.sleep(0.2)
    finally:
        mine.stop()
    assert reads == ["canvas"]


def test_a_piece_of_a_question_is_told_by_its_letter_or_its_roman_number():
    assert all(questions.is_under(name, "1") for name in ("1a", "1 (b)", "1(ii)", "1.iv", "Question 1, part a", "Q1a")) and not any(questions.is_under(name, "1") for name in ("1", "10a", "11(ii)", "2a", "1 apple"))


def test_the_yes_to_what_was_typed_goes_with_the_way_it_was_given_for(tmp_path):
    mine, world, _, _ = home(tmp_path)
    connect(mine, world)
    mine._let_typed()
    assert mine._own.typed is True
    told = []
    mine._own.let_typed = told.append
    mine._retire = lambda *a, **k: None
    mine.connect("canvas", "feed", {"link": LINK})
    assert told and told[-1] is False


def test_the_small_program_the_browser_starts_is_read_as_utf8_whatever_the_users_folder_is_called(tmp_path):
    aid = Helper(tmp_path / "김지우" / "school", registry=MemoryRegistry(), now=lambda: NOW, here=True, python="python.exe")
    aid.set_up()
    said = next((tmp_path / "김지우" / "school").glob("*.bat")).read_bytes().decode("utf-8").replace("\r", "").split("\n")
    assert [one for one in said if one][:2] == ["@echo off", "chcp 65001 >nul"]


def test_disconnecting_in_the_middle_of_a_reading_ends_it_and_nothing_is_written_back(tmp_path):
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    clock[0] = LATER
    waits, went = [], []

    def pause():
        waits.append(1)
        if len(waits) == 4:  # part-way through the lists: the user presses Disconnect, on another thread
            import threading

            threading.Thread(target=lambda: went.append(mine.disconnect("canvas"))).start()
            until(lambda: mine._own._leaving)

    mine._own._waits = pause
    mine._own.turn()
    until(lambda: bool(went))
    assert len(waits) == 4 and world.killed == 1  # its browser is ended there and then, and nothing more is asked
    assert not (tmp_path / "own").exists()
    time.sleep(0.05)
    assert not (tmp_path / "own").exists() and mine._own._leaving is False
    connect(mine, world)  # and a new sign-in begins afresh
    assert place(mine)["state"]["connected"] is True


# ------------------------------------------------------------ what was read before outlasts one bad reading


def test_a_course_whose_work_could_not_be_listed_once_keeps_its_work_and_what_the_user_said_of_it(tmp_path):
    world = World({"courses": COURSES[:1], "lists": {"1": dict(LISTS["1"])}})
    mine, _, _, clock = home(tmp_path, world)
    connect(mine, world)
    lab = due(mine)["Lab report 3"]
    mine.sort_as(lab["id"], "other")
    world.canvas.made["lists"]["1"]["assignment_groups"] = "refused"
    read_again(mine, clock)
    kept = due(mine)["Lab report 3"]
    assert kept["sort"] == "other" and kept["due"] == lab["due"]
    course = json.loads((tmp_path / "own" / "sites" / site_dir(SITE) / "read.json").read_text(encoding="utf-8"))["courses"][0]
    assert course["trouble"] == {"groups": "refused"} and course["stale"] is True and course["groups"][0]["assignments"]
    world.canvas.made["lists"]["1"]["assignment_groups"] = LISTS["1"]["assignment_groups"]
    read_again(mine, clock)
    back = due(mine)["Lab report 3"]
    assert back["sort"] == "other" and not back.get("first") and not back.get("posted")  # nothing of it is news


def test_what_the_user_said_of_a_thing_is_kept_a_while_after_a_place_stops_listing_it_and_then_goes(tmp_path):
    made = Home(tmp_path)
    made.sign_in()
    made.here.mark("gradescope:bio201:lab report 3", True)
    terms = made.site.terms
    made.site.terms = [(name, [one for one in rows if one[0] != "101"]) for name, rows in terms]  # left out of the list of courses once
    made.later(3)
    made.here.check()
    assert "Lab report 3" not in [one["title"] for one in made.due()]
    made.site.terms = terms
    made.later(3)
    made.here.check()
    assert next(one for one in made.due() if one["title"] == "Lab report 3")["ticked"] is True


def test_a_tick_made_through_noirs_browser_is_there_after_the_calendar_link_and_back(tmp_path):
    feed = "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:event-assignment-3\r\nDTSTART:20261230T180000Z\r\nSUMMARY:Lab report 3 [BIO 201]\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    todo = work(3, "Lab report 3", due_at="2026-12-30T18:00:00Z", submission=None)
    world = World({"courses": COURSES[:1], "lists": {"1": {**LISTS["1"], "assignment_groups": [{"id": "11", "name": "Labs", "assignments": [todo]}]}}})
    mine, _, _, _ = home(tmp_path, world, get=feed_get(feed))
    connect(mine, world)
    mine.sort_as("canvas:assignment:3", "other")
    mine.connect("canvas", "feed", {"link": LINK})
    assert due(mine)["Lab report 3"]["sort"] == "other"
    connect(mine, world)
    assert due(mine)["Lab report 3"]["id"] == "canvas:assignment:3" and due(mine)["Lab report 3"]["sort"] == "other"


def test_what_the_user_took_off_after_a_change_of_way_does_not_come_back(tmp_path):
    feed = "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:event-assignment-3\r\nDTSTART:20261230T180000Z\r\nSUMMARY:Lab report 3 [BIO 201]\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    todo = work(3, "Lab report 3", due_at="2026-12-30T18:00:00Z", submission=None)
    world = World({"courses": COURSES[:1], "lists": {"1": {**LISTS["1"], "assignment_groups": [{"id": "11", "name": "Labs", "assignments": [todo]}]}}})
    mine, _, _, _ = home(tmp_path, world, get=feed_get(feed))
    connect(mine, world)
    mine.sort_as("canvas:assignment:3", "exam")
    mine.mark("canvas:assignment:3", True)
    mine.connect("canvas", "feed", {"link": LINK})
    lab = due(mine)["Lab report 3"]
    assert lab["sort"] == "exam" and lab["ticked"] is True
    mine.sort_as(lab["id"], "")
    mine.mark(lab["id"], False)
    mine.check("canvas")
    assert due(mine)["Lab report 3"]["sort"] == "hand_in" and not due(mine)["Lab report 3"].get("ticked")


def test_a_course_shut_to_the_student_keeps_what_was_read_of_it_and_no_nameless_one_takes_its_place(tmp_path):
    asked, heard, _ = reading({"courses": COURSES[:1], "finished": [{"id": "7", "access_restricted_by_date": True}], "lists": LISTS})
    assert [one["course"]["id"] for one in heard if one["type"] == "course"] == ["1"] and heard[-1]["listed"] == ["1", "7"]
    kept = Host(tmp_path, lambda message: None)
    for ident in ("1", "7"):
        kept.hear({"type": "course", "site": SITE, "course": {"id": ident, "name": f"Course {ident}", "groups": [], "modules": []}})
    kept.hear({"type": "read", "site": SITE, "kind": "canvas", "listed": ["1", "7"]})
    for one in heard:
        kept.hear(one)
    courses = json.loads((tmp_path / "sites" / site_dir(SITE) / "read.json").read_text(encoding="utf-8"))["courses"]
    assert [(one["id"], one["name"]) for one in courses] == [("1", "Introductory Biology"), ("7", "Course 7")] and courses[1]["stale"] is True


def test_where_the_site_will_not_say_which_courses_are_over_those_read_before_are_kept(tmp_path):
    kept = Host(tmp_path, lambda message: None)
    for made in ({"courses": COURSES[:2], "lists": LISTS}, {"courses": [], "finished": "refused", "lists": {}}):
        for one in reading(made)[1]:
            kept.hear(one)
    courses = json.loads((tmp_path / "sites" / site_dir(SITE) / "read.json").read_text(encoding="utf-8"))["courses"]
    assert [one["name"] for one in courses] == ["Introductory Biology", "Calculus II"]


def test_courses_of_a_running_term_are_read_before_shells_with_no_term_and_what_was_left_out_is_said():
    shells = [{"id": str(100 + n), "name": f"Training {n}", "term": {"name": "Default Term"}} for n in range(own.MOST_COURSES + 1)]
    running = {**COURSES[0], "term": {"name": "Winter 2027", "start_at": "2026-12-01T08:00:00Z", "end_at": "2027-03-20T07:00:00Z"}}
    empty = {name: [] for name in ("assignment_groups", "modules", "tabs", "pages")}
    _, heard, ended = reading({"courses": [*shells, running], "lists": {**{one["id"]: empty for one in shells}, "1": LISTS["1"]}})
    names = [one["course"]["name"] for one in heard if one["type"] == "course"]
    assert "Introductory Biology" in names and len(names) == own.MOST_COURSES
    assert ended == ("read", f"It reads {own.MOST_COURSES} courses at most. Not read: Training {own.MOST_COURSES - 1}, Training {own.MOST_COURSES}")


# ------------------------------------------------------------ trouble on this computer


def test_what_cannot_be_written_down_is_said_and_not_tried_again_every_few_seconds(tmp_path, monkeypatch):
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    real = hosting.write_whole
    monkeypatch.setattr(hosting, "write_whole", lambda path, text: (_ for _ in ()).throw(OSError("the disk is full")) if path.name == "read.json" else real(path, text))
    clock[0] = LATER
    begun = len(world.starts)
    for _ in range(15):  # five minutes of looking every twenty seconds
        mine._own.turn()
        clock[0] = clock[0] + timedelta(seconds=20)
    assert len(world.starts) == begun + 1 and mine._own.status()["state"] == "unreached" and mine._own.status()["why"] == own.NOT_WRITTEN


def test_a_sign_in_that_worked_is_kept_though_its_first_reading_could_not_be_written_down(tmp_path, monkeypatch):
    mine, world, _, _ = home(tmp_path)
    real = hosting.write_whole
    monkeypatch.setattr(hosting, "write_whole", lambda path, text: (_ for _ in ()).throw(OSError("held")) if path.name == "read.json" else real(path, text))
    connect(mine, world)
    assert place(mine)["state"]["connected"] is True and place(mine)["state"]["own"]["why"] == own.NOT_WRITTEN


def test_a_file_that_cannot_be_kept_is_said_and_asked_for_no_more(tmp_path, monkeypatch):
    kept = Host(tmp_path, lambda message: None)
    real = hosting.write_whole
    monkeypatch.setattr(hosting, "write_whole", lambda path, text: (_ for _ in ()).throw(OSError("too long a path")) if "files" in path.parts else real(path, text))
    kept.hear({"type": "file", "site": SITE, "course": "1", "file": "5", "name": "sheet.pdf", "data": "AAAA"})
    assert "couldn't keep it" in json.loads((tmp_path / "sites" / site_dir(SITE) / "files.json").read_text(encoding="utf-8"))["1/5"]["failed"]


def test_a_file_another_program_is_reading_just_now_is_waited_for(tmp_path, monkeypatch):
    real, tries = hosting.os.replace, []

    def held(draft, path):
        tries.append(1)
        if len(tries) < 3:
            raise PermissionError("it is open")
        real(draft, path)

    monkeypatch.setattr(hosting.os, "replace", held)
    monkeypatch.setattr(hosting, "PUT_WAIT", 0, raising=False)
    hosting.write_whole(tmp_path / "read.json", "{}")
    assert (tmp_path / "read.json").read_text(encoding="utf-8") == "{}"


def test_a_kept_file_another_program_holds_as_noir_opens_is_never_written_over(tmp_path, monkeypatch):
    monkeypatch.setattr(connections, "READ_WAIT", 0, raising=False)
    where = tmp_path / "connections.json"
    first = Connections(path=where, keys=MemoryKeys(), get=feed_get(), now=lambda: NOW)
    first.connect("canvas", "feed", {"link": LINK})
    was, real = where.read_bytes(), Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (_ for _ in ()).throw(PermissionError("held")) if self == where else real(self, *a, **k))
    mine = Connections(path=where, keys=MemoryKeys(), get=feed_get(), now=lambda: NOW)
    assert "nothing is kept until" in mine.listing()["note"]
    mine.connect("canvas", "feed", {"link": LINK})
    assert where.read_bytes() == was
    mine._state.clear()
    mine._write_file()
    assert where.read_bytes() == was  # whatever asks for it to be written
    # Nor is a sign-in Noir's own browser keeps deleted, while the page says nothing was changed.
    gone = []
    monkeypatch.setattr(mine._own, "remove", lambda *a, **k: gone.append(1))
    mine.disconnect("canvas")
    assert gone == [] and where.read_bytes() == was


def test_a_kept_file_held_for_a_moment_is_read_once_it_is_let_go_of(tmp_path, monkeypatch):
    monkeypatch.setattr(connections, "READ_WAIT", 0, raising=False)
    where, tries = tmp_path / "connections.json", []
    Connections(path=where, keys=MemoryKeys(), get=feed_get(), now=lambda: NOW).connect("canvas", "feed", {"link": LINK})
    real = Path.read_text

    def held(self, *a, **k):
        if self == where and len(tries) < 3:
            tries.append(1)
            raise PermissionError("held")
        return real(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", held)
    assert place(Connections(path=where, keys=MemoryKeys(), get=feed_get(), now=lambda: NOW))["state"]["connected"] is True


# ------------------------------------------------------------ which site, which browser, which order


def test_let_into_two_course_sites_noir_goes_by_the_same_one_every_time(tmp_path):
    aid = Helper(tmp_path, registry=MemoryRegistry(), now=lambda: NOW, here=True)
    for site, read, works in (("https://canvas.one.test", "2026-12-23T09:00:00Z", 3), ("https://canvas.two.test", "2026-12-23T09:30:00Z", 1)):
        folder = tmp_path / "sites" / site_dir(site)
        folder.mkdir(parents=True)
        (folder / "read.json").write_text(json.dumps({"kind": "canvas", "site": site, "read": read, "courses": [{"id": "1", "groups": [{"assignments": [{}] * works}]}]}), encoding="utf-8")
    assert aid.handed("canvas")[0]["site"] == "https://canvas.one.test"
    # A school left behind: what was read of it months ago is not gone by for having held more.
    one = tmp_path / "sites" / site_dir("https://canvas.one.test") / "read.json"
    one.write_text(one.read_text(encoding="utf-8").replace("2026-12-23T09:00:00Z", "2026-10-01T09:00:00Z"), encoding="utf-8")
    assert aid.handed("canvas")[0]["site"] == "https://canvas.two.test"


def test_read_now_still_reads_after_the_helper_was_disconnected_and_connected_again(tmp_path):
    clock = [NOW]
    aid = Helper(tmp_path, registry=MemoryRegistry(), now=lambda: clock[0], here=True, python="python.exe")
    asked = lambda: json.loads((tmp_path / "orders.json").read_text(encoding="utf-8"))["read"]  # noqa: E731
    for _ in range(5):
        aid.want(read=True)
    before = asked()  # the browser remembers the last order it carried out
    aid.remove()
    clock[0] = NOW + timedelta(minutes=1)
    aid.want(read=True)
    assert asked() > before


def test_the_browser_that_was_signed_in_with_is_used_though_another_is_installed_later(tmp_path):
    world, clock = World(found=("Edge", "msedge.exe")), [NOW]
    mine = browser(tmp_path, world, clock)
    sign_in(mine, world)
    world.found, world.others = ("Chrome", "chrome.exe"), [("Edge", "msedge.exe")]
    clock[0] = LATER
    assert mine.turn() is True and mine.status()["state"] == "read"


def test_a_next_page_that_climbs_out_of_the_sites_lists_is_not_followed():
    for path in ("/api/v1/../../logout", "/api/v1/courses/%2e%2e/%2E%2E/../logout", "/api/v1/.."):
        assert own.following(SITE, f'<{SITE}{path}>; rel="next"') == "", path
    assert own.following(SITE, f'<{SITE}/api/v1/courses?page=2>; rel="next"') == "/api/v1/courses?page=2"


def test_a_pasted_quiz_address_is_not_looked_up_as_the_assignment_of_that_number(tmp_path):
    mine, world, _, _ = home(tmp_path)
    connect(mine, world)
    said = mine.fetch("canvas", f"{SITE}/courses/1/quizzes/3")
    assert said["ok"] is False and "own address" in said["why"]
    assert mine.fetch("canvas", f"{SITE}/courses/1/assignments/3")["ok"] is True


# ------------------------------------------------------------ dates


def test_an_assignment_with_a_year_typed_wrong_stops_nothing(tmp_path):
    odd = [work(20 + n, f"Set {year}", due_at=f"{year}-12-30T07:59:00Z", submission=None) for n, year in enumerate(("0026", "1926", "1969", "9999"))]
    world = World({"courses": COURSES[:1], "lists": {"1": {**LISTS["1"], "assignment_groups": [{"id": "11", "name": "Sets", "assignments": [*odd, work(3, "Lab report 3")]}]}}})
    mine, _, _, _ = home(tmp_path, world)
    connect(mine, world)
    assert "Lab report 3" in due(mine) and {one["title"] for one in mine.listing()["due"]["undated"]} == {"Set 0026", "Set 1926", "Set 1969", "Set 9999"}


def test_a_date_the_calendar_link_gives_later_is_taken_where_the_old_reading_had_none_or_another_hour(tmp_path):
    feed = "BEGIN:VCALENDAR\r\n" + "".join(f"BEGIN:VEVENT\r\nUID:event-assignment-{n}\r\nDTSTART:20261230T{at}Z\r\nSUMMARY:{name} [BIO 201]\r\nEND:VEVENT\r\n" for n, name, at in ((3, "No date yet", "180000"), (4, "Moved earlier", "170000"))) + "END:VCALENDAR\r\n"
    rows = [work(3, "No date yet", due_at=None, submission=None), work(4, "Moved earlier", due_at="2026-12-30T20:00:00Z", submission=None)]
    world = World({"courses": COURSES[:1], "lists": {"1": {**LISTS["1"], "assignment_groups": [{"id": "11", "name": "Sets", "assignments": rows}]}}})
    mine, _, keys, clock = home(tmp_path, world, get=feed_get(feed))
    mine.connect("canvas", "feed", {"link": LINK})
    connect(mine, world)
    assert due(mine)["Moved earlier"]["due"] == "2026-12-30T20:00:00Z" and "No date yet" not in due(mine)  # a fresh reading's own word stands
    clock[0] = NOW + timedelta(hours=canvas.STALE_HOURS + 1)
    mine.check("canvas")
    assert due(mine)["Moved earlier"]["due"] == "2026-12-30T17:00:00Z" and due(mine)["No date yet"]["due"] == "2026-12-30T18:00:00Z"


def test_a_gradescope_thing_with_a_release_and_no_due_date_is_not_due_when_it_was_released(tmp_path):
    made = Home(tmp_path)
    made.site.pages["/courses/101"] = course_page('<tr role="row"><th class="table--primaryLink"><a href="/courses/101/assignments/9">Reading log</a></th><td class="submissionStatus"><div>No Submission</div></td>'
                                                  f'<td><div class="submissionTimeChart"><time class="submissionTimeChart--releaseDate" datetime="{stamp(-9)}">Dec 12 at 9:00AM</time></div></td></tr>')
    made.sign_in()
    assert "Reading log" not in [one["title"] for one in made.due()] and "Reading log" in [one["title"] for one in made.here.listing()["due"]["undated"]]


# ------------------------------------------------------------ whose lectures


def named(name="BIO 201 A", term="Autumn 2026"):
    return {"name": name, "full": f"{name}: Introductory Biology", "term": term, "start": ""}


@pytest.mark.parametrize("course, folder, fits", [
    ("BIO 201 A", "BIO 201 Section B Au 26", None), ("BIO 201 A", "BIO 201 Lecture B Autumn 2026", None), ("BIO 201 A", "B: BIO 201 Au 26", None), ("BIO 201 001", "BIO 201-LEC-002 Fall 2026", None),
    ("BIO 201 A", "BIO 201 Section A Au 26", (True, 3)), ("BIO 201 001", "BIO 201-LEC-001 Fall 2026", (True, 3)), ("BIO 201", "CHEM 142 and BIO 201 study group Fall 2026", (True, 1)), ("BIO 201", "BIO 201 Section B Fall 2026", (True, 1)),
    # Words and numbers that are no section of it, and a room that is no other course.
    ("BIO 201 A", "BIO 201 Lectures by Prof Lee Autumn 2026", (True, 2)), ("BIO 201 A", "BIO 201 Lecture 1-30 Autumn 2026", (True, 2)), ("BIO 201 A", "BIO 201 Lecture 01 Autumn 2026", (True, 2)), ("BIO 201 A", "BIO 201 Kane 120 Autumn 2026", (True, 2)),
    ("BIO 201 001", "BIO 201 Lecture 002 Autumn 2026", None), ("BIO 201 A", "BIO 201 CHEM 142 Autumn 2026", (True, 1)), ("BIO 201 A", "Chem 142 and BIO 201 Autumn 2026", (True, 1)),
])
def test_another_sections_folder_is_told_however_it_says_its_section(course, folder, fits):
    assert finding.fit(named(course), {"name": folder}) == fits


def test_a_course_whose_name_says_its_term_is_told_from_folders_all_the_same():
    mine = named("BIO 201 A Au 26")
    assert finding.words_for(mine)[:2] == ["BIO 201 A", "BIO 201"] and finding.fit(mine, {"name": "BIO 201 A Autumn 2026"}) == (True, 4) and finding.fit(mine, {"name": "BIO 201 B Au 26"}) is None


# ------------------------------------------------------------ a page as its site shows it


def said(page):
    return markup.text_of(markup.blocks_of(page))


def test_no_words_of_a_long_paragraph_a_long_listing_or_a_page_with_a_picture_in_it_are_lost():
    assert said("<p>" + "word " * 2000 + "Answer in under 300 words.</p>").endswith("Answer in under 300 words.")
    assert said("<pre>" + "\n".join(f"line {n}" for n in range(900)) + "</pre>").endswith("line 899")
    assert said("<p>Read the sheet.</p><embed src='https://canvas.school.test/x.pdf'><p>1. Why?</p>").endswith("1. Why?")
    shown = said("<p>Read the sheet.</p><p><embed src='https://canvas.school.test/x.pdf'></p><p>1. Why?</p>")
    assert "something shown in the page" in shown, shown  # and that something stood there is said
    picture = "<p>Look:</p><img src='data:image/png;base64," + "QUJD" * 60_000 + "'><p>Then answer.</p>"
    assert said(picture).endswith("Then answer.") and "QUJD" not in said(picture)
    assert markup.was_cut("<p>" + "word " * 60_000) and not markup.was_cut(picture)


def test_instructions_longer_than_noir_reads_say_so(tmp_path):
    long = work(3, "Lab report 3", description="<p>" + "word " * 60_000 + "</p>")
    world = World({"courses": COURSES[:1], "lists": {"1": {**LISTS["1"], "assignment_groups": [{"id": "11", "name": "Labs", "assignments": [long]}]}}})
    mine, _, _, _ = home(tmp_path, world)
    connect(mine, world)
    assert any("longer than Noir reads" in line for line in mine.asks(["canvas:assignment:3"])["cant"])


@pytest.mark.parametrize("page, shown", [
    ('<p style="background-color:#7a0019;color:#ffffff;">Only ONE prompt.</p>', True), ('<div style="background:#333"><h3 style="color:white">Question 1</h3></div>', True), ('<td bgcolor="#224466"><font color="white">Due</font></td>', True),
    ('<p style="color:#ffffff;">unseen</p>', False), ('<p style="background:#fdfdfd;color:#fff">unseen</p>', False), ('<font color="white">unseen</font>', False), ('<p style="color:rgb(255 255 255)">unseen</p>', False),
    ('<p style="color:#fffffe">unseen</p>', False), ('<p style="opacity:0.01">unseen</p>', False), ('<p style="font-size:1pt">unseen</p>', False), ('<p style="position:absolute;left:-9999em">unseen</p>', False),
    ('<p style="overflow:hidden;height:0">unseen</p>', False), ('<p style="clip:rect(0,0,0,0);position:absolute">unseen</p>', False), ('<p style="color:hsl(0,0%,100%)">unseen</p>', False), ('<p style="color:navy">Seen.</p>', True),
    # What a browser writes back for a background, and one that can't be told: white on it is still white on white.
    ('<p style="color: rgb(255, 255, 255); background: rgb(255, 255, 255) none repeat scroll 0% 0%;">unseen</p>', False), ('<p style="color:#fff;background:no-repeat white">unseen</p>', False), ('<p style="color:#fff;background:linear-gradient(#fff,#fff)">unseen</p>', False),
    ('<p style="color:#fff;background:var(--bg)">unseen</p>', False), ('<p style="color:#fff;background:lightyellow">unseen</p>', False), ('<p style="color:#fff;background-color:#e8e8e8">unseen</p>', False), ('<p style="color:lightyellow">Faint, and seen.</p>', True),
    ('<p style="color:#fff;background:rgb(74, 46, 131) none repeat scroll 0% 0%">Seen.</p>', True), ('<p style="color:#fff;background:navy">Seen.</p>', True), ('<p style="color:#fff;background:url(band.png) no-repeat">Seen.</p>', True), ('<p style="color:#fff;background:linear-gradient(to right, #fff, #224)">Seen.</p>', True),
])
def test_what_a_page_hides_is_told_by_what_is_seen_and_not_by_how_it_is_written(page, shown):
    page = f"<table><tr>{page}</tr></table>" if page.startswith("<td") else page
    blocks = markup.blocks_of(page)
    assert (not markup.hidden_in(blocks)) is shown and bool(markup.text_of(blocks)) is shown


def test_an_unclosed_hidden_paragraph_hides_itself_and_not_the_rest_of_the_page():
    blocks = markup.blocks_of('<p style="display:none">for a program<p>Answer both parts.<p>Show your work.')
    assert markup.text_of(blocks) == "Answer both parts.\n\nShow your work." and markup.hidden_in(blocks) == ["for a program"]


def test_a_list_whose_items_are_paragraphs_keeps_its_numbers_and_is_split_into_its_questions():
    page = "<ol><li><p>Explain osmosis.</p><p>Use a drawing.</p></li><li><p>Explain diffusion.</p></li></ol>"
    assert said(page).startswith("1. Explain osmosis.") and "2. Explain diffusion." in said(page)
    parts = questions.split(markup.blocks_of(page))
    assert [one["label"] for one in parts["questions"]] == ["1", "2"] and markup.text_of(parts["questions"][0]["blocks"]) == "Explain osmosis.\n\nUse a drawing."


def test_words_crossed_out_on_a_page_are_drawn_so_and_never_said_as_if_they_stood():
    blocks = markup.blocks_of("<p>Due <s>Friday</s> <del>Saturday</del> <span style='text-decoration:line-through'>Sunday</span> Monday.</p>")
    assert markup.text_of(blocks) == "Due Monday." and [run["t"] for run in blocks[0]["runs"] if run.get("s")] == ["Friday", "Saturday", "Sunday"]


def test_two_numbered_sections_are_told_apart_by_their_headings_or_not_split():
    ask = lambda *asked: "<ol>" + "".join(f"<li>{one}</li>" for one in asked) + "</ol>"  # noqa: E731
    two = "<h3>Section A</h3>" + ask("Explain osmosis.", "Why is it slow?") + "<h3>Section B: Diffusion</h3>" + ask("Define diffusion.", "Compare the two.", "How fast is it?")
    parts = questions.split(markup.blocks_of(two))
    assert [one["label"] for one in parts["questions"]] == ["Section A, 1", "Section A, 2", "Section B, 1", "Section B, 2", "Section B, 3"]
    assert questions.label_of("Section B, 2", [one["label"] for one in parts["questions"]]) == "Section B, 2"
    unnamed = questions.split(markup.blocks_of(ask("Explain osmosis.", "Why is it slow?") + "<p>Then these.</p>" + ask("Define diffusion.", "Compare the two.")))
    assert unnamed["found"] == "" and len(unnamed["questions"]) == 1  # whole, rather than one section's questions passed over


def test_a_list_to_look_over_before_handing_in_is_no_second_list_of_questions():
    ask = lambda *asked: "<ol>" + "".join(f"<li>{one}</li>" for one in asked) + "</ol>"  # noqa: E731
    page = ask("Explain osmosis.", "Why is it slow?", "Define diffusion.") + "<p>Before you hand in:</p>" + ask("Did you show your work?", "Did you check units?")
    assert [one["label"] for one in questions.split(markup.blocks_of(page))["questions"]] == ["1", "2", "3"]


def test_roman_parts_and_a_minus_sign_after_a_questions_number():
    parts = questions.split(markup.blocks_of("".join(f"<p>Part {n}</p><p>Explain it.</p>" for n in ("I", "II", "III", "IV", "V"))))
    assert [one["label"] for one in parts["questions"]] == ["I", "II", "III", "IV", "V"]
    minus = questions.split(markup.blocks_of("<p>Problem 1 -3x + 4 = 0</p><p>Problem 2 - Solve for y.</p>"))
    assert [markup.text_of(one["blocks"]) for one in minus["questions"]] == ["-3x + 4 = 0", "Solve for y."]


@pytest.mark.parametrize("junk", ["<a ", "<!--", "<", "<p style='", "</", "&#", "<![CDATA["])
def test_a_page_of_broken_markup_is_read_in_no_time(junk):
    begun = time.monotonic()
    markup.blocks_of("<p>Read this.</p>" + junk * (200_000 // len(junk)))
    assert time.monotonic() - begun < 3
