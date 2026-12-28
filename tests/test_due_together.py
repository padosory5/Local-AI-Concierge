"""What is due, put together (the school pilot, step 5): a course's list pasted from Gradescope
is read by code and nothing reaches Gradescope; a thing two places list is shown once only
when its course, its name and its day all agree; a Done ticked in Noir and a series of
calendar events hidden from Home are the user's own, kept beside the connections, and go with
the place they belong to. Canvas is played by the stand-ins of test_connections.py, and no
test reaches the internet."""

import json
from datetime import date, datetime, timedelta, timezone

import pytest

from concierge.connections import (CATALOG, KEPT_GONE_DAYS, MAX_MARKS, NO_COURSE, NOT_KNOWN, NOT_LISTED, NOTHING_PASTED, PASTE_IT, REPEATS, Connections, MemoryKeys, _pair,
                                   connections_path, gradescope)
from concierge.connections.shape import HANDED_IN, NOT_HANDED_IN, NOTHING, ConnectionProblem, item, moment
from tests.test_connections import BASE, LINK, NOW, TOKEN, Reply, School

LOCAL = datetime(2026, 12, 19, 14, 10).astimezone()  # this computer's own clock, so days come out the same in any time zone


def local(month, day, hour, minute=0, year=2026):
    return datetime(year, month, day, hour, minute).astimezone()


TABLE = ("Name\tStatus\tReleased\tDue (PST)\n"
         "Quiz 6\tNo Submission\tDec 15 at 9:00AM\tDec 22 at 5:00PM\n"
         "Lab report 3\tSubmitted\tDec 10 at 12:00AM\tDec 23 at 11:59PM\n"
         "Problem set 5\t8.5 / 10.0\tDec 15 at 9:00AM\tDec 24 at 5:00PM\tLate Due Date: Dec 26 at 5:00PM\n"
         "Lab report 4\tNo Submission\n")


# ---------------------------------------------------------------- the paste, read by code


def test_a_table_copied_row_by_row_is_read_for_each_name_its_status_and_its_due_date():
    read = gradescope.read_list(TABLE, "BIO 201", LOCAL, "canvas")
    assert [(one["title"], one["state"], one["due"], one["day"], one["of"], one["course"], one["kind"]) for one in read["items"]] == [
        ("Quiz 6", NOT_HANDED_IN, item("x", "y", "z", local(12, 22, 17))["due"], False, "canvas", "BIO 201", "assignment"),
        ("Lab report 3", HANDED_IN, item("x", "y", "z", local(12, 23, 23, 59))["due"], False, "canvas", "BIO 201", "assignment"),
        ("Problem set 5", HANDED_IN, item("x", "y", "z", local(12, 24, 17))["due"], False, "canvas", "BIO 201", "assignment")]  # the late due date is not the due date
    assert read["left"] == ["Lab report 4"]  # a name with no due date is left out and named; a column's heading is no name
    assert [one["id"] for one in read["items"]] == ["gradescope:bio201:quiz 6", "gradescope:bio201:lab report 3", "gradescope:bio201:problem set 5"]
    assert all(one["link"] == "" and "ref" not in one for one in read["items"])  # nothing to open or fetch: Noir never reaches the place


def test_a_paste_that_comes_a_cell_to_a_line_is_read_the_same():
    lines = "\n".join(cell for row in TABLE.splitlines() for cell in row.split("\t"))
    assert [(one["title"], one["state"], one["due"]) for one in gradescope.read_list(lines, "BIO 201", LOCAL)["items"]] == \
           [(one["title"], one["state"], one["due"]) for one in gradescope.read_list(TABLE, "BIO 201", LOCAL)["items"]]


@pytest.mark.parametrize("written, due", [
    ("Essay\nDue: Jan 8 at 11:59PM", local(1, 8, 23, 59, 2027)),  # a day with no year, the nearest one: in December that is next month
    ("Essay\nReleased: Dec 1\nJan 8 at 9:30 AM", local(1, 8, 9, 30, 2027)),  # the release was labelled, so the other date is the due date
    ("Essay\tJan 8, 2027 at 11:59 PM", local(1, 8, 23, 59, 2027)),
    ("Essay\tJanuary 8, 2027 23:59", local(1, 8, 23, 59, 2027)),
    ("Essay\t8 Jan 2027 14:00", local(1, 8, 14, 0, 2027)),
    ("Essay\t2027-01-08 23:59:00 -0800", local(1, 8, 23, 59, 2027)),
    ("Essay\tDec 30\tJan 8", date(2027, 1, 8)),  # a date with no time is a whole day
    ("Essay\nDec 1 at 12:00AM\nJan 8 at 12:00PM\nJan 10 at 12:00PM", local(1, 8, 12, 0, 2027)),  # release, due, late due
    ("Essay\nNo Submission\nDec 1 at 12:00AMJan 8 at 11:59PMLate Due Date: Jan 10 at 11:59PM", local(1, 8, 23, 59, 2027)),  # copied with nothing between
    ("Essay\tDec 30Jan 8", date(2027, 1, 8)),
    ("Essay\nReleased: Dec 1\nJan 8 at 9:30 AM\nJan 10 at 9:30 AM", local(1, 8, 9, 30, 2027)),  # the release labelled: of the rest, the first is the due date
    ("Essay\tJan 8 at 12:00AM", local(1, 8, 0, 0, 2027)),  # midnight, not noon
    ("Essay\tJan 8 at 12:30PM", local(1, 8, 12, 30, 2027)),
    ("Essay\t10\t-- / 10.0\tJan 8 at 5:00PM", local(1, 8, 17, 0, 2027)),  # a cell of points is no name, and the date after it is still the essay's
])
def test_the_due_date_is_found_however_the_paste_writes_it(written, due):
    read = gradescope.read_list(written, "ENGL 110", LOCAL)
    assert read["left"] == []
    (one,) = read["items"]
    assert one["title"] == "Essay" and one["due"] == item("x", "y", "z", due)["due"] and one["day"] is (not isinstance(due, datetime))


def test_two_assignments_of_one_name_are_both_kept_and_a_long_list_is_cut():
    read = gradescope.read_list("Reading\tJan 8\nReading\tJan 15\n", "ENGL 110", LOCAL)
    assert [one["id"] for one in read["items"]] == ["gradescope:engl110:reading:2027-01-08", "gradescope:engl110:reading:2027-01-15"]  # known by their days
    same_day = gradescope.read_list("Reading\tJan 8\nReading\tJan 8\n", "ENGL 110", LOCAL)
    assert [one["id"] for one in same_day["items"]] == ["gradescope:engl110:reading:2027-01-08", "gradescope:engl110:reading:2027-01-08:2"]
    many = "\n".join(f"Problem {n}\tJan {1 + n % 28}" for n in range(gradescope.MAX_ITEMS + 20))
    assert len(gradescope.read_list(many, "MATH 240", LOCAL)["items"]) == gradescope.MAX_ITEMS


@pytest.mark.parametrize("pasted, why", [
    ("", gradescope.NOTHING_DATED), ("Quiz 6\nNo Submission\nLab report 4", gradescope.NOTHING_DATED), ("Name\tStatus\tReleased\tDue", gradescope.NOTHING_DATED),
    ("x" * (gradescope.MAX_PASTE_CHARS + 1), gradescope.TOO_LONG),
])
def test_a_paste_with_nothing_dated_or_far_too_long_is_said_with_what_to_do(pasted, why):
    with pytest.raises(ConnectionProblem) as told:
        gradescope.read_list(pasted, "BIO 201", LOCAL)
    assert str(told.value) == why


def test_gradescope_has_a_way_that_reaches_nothing_beside_the_one_that_checks_it():
    place = CATALOG["gradescope"]
    check, way = place.ways
    assert check.key == gradescope.CHECK and check.window and not check.pasted  # the way that signs in is held in tests/test_gradescope_check.py
    assert way.pasted and not way.settings and not way.gives and way.states and way.due and not way.holds
    assert not (place.check or place.listed or place.fetch) and place.paste is gradescope.read_list and place.beside
    assert "Nothing is reached" in way.note and "through Canvas" in way.note and "A pasted list: nothing" in place.leaves and place.pastes.stale


# ---------------------------------------------------------------- a thing two places list


def canvas_thing(title, due, kind="assignment", state=NOTHING, course="BIO 201"):
    return item("canvas", f"feed:event-{kind}-{title}", title, due, course=course, kind=kind, state=state)


def pasted_thing(title, due, state=NOTHING, course="BIO 201", of="canvas"):
    return {**item("gradescope", f"{course}:{title}", title, due, course=course, kind="assignment", state=state), **({"of": of} if of else {})}


NAMES = {"canvas": "Canvas", "gradescope": "Gradescope"}


def test_one_row_only_when_the_course_the_name_and_the_day_agree_with_the_earlier_time_and_the_settled_word():
    others = [canvas_thing("HW 3", date(2026, 12, 22)), canvas_thing("Essay", local(12, 23, 23, 59), state=NOT_HANDED_IN)]
    pairs, alone = _pair([pasted_thing("hw3", local(12, 22, 17), HANDED_IN), pasted_thing("ESSAY!", local(12, 23, 9))], others, NAMES)
    assert alone == [] and len(pairs) == 2
    hw, essay = others
    # The calendar's day with no time and the paste's 17:00 that day: one row, at 17:00, handed in as the paste said.
    assert hw["also"] == ["Gradescope"] and hw["merged"] == ["gradescope:BIO 201:hw3"] and hw["due"] == item("x", "y", "z", local(12, 22, 17))["due"] and hw["day"] is False
    assert hw["state"] == HANDED_IN and hw["id"] == "canvas:feed:event-assignment-HW 3"  # Canvas's row stands for both, by its own id
    assert essay["due"] == item("x", "y", "z", local(12, 23, 9))["due"] and essay["state"] == NOT_HANDED_IN  # the place's own word stays where neither is settled
    assert not any("merged_with" in one for one in others)


@pytest.mark.parametrize("pasted, why", [
    (pasted_thing("HW 3", local(12, 24, 17)), "another day"), (pasted_thing("HW 3", local(12, 22, 17), course="MATH 240"), "another course"),
    (pasted_thing("Homework 3", local(12, 22, 17)), "another name"), (pasted_thing("Lecture", local(12, 22, 10)), "a calendar event is never paired"),
    (pasted_thing("HW 3", local(12, 22, 17), of="panopto"), "a list for another place's course"),
])
def test_anything_less_than_all_three_agreeing_stays_two_rows(pasted, why):
    others = [canvas_thing("HW 3", date(2026, 12, 22)), canvas_thing("Lecture", local(12, 22, 10), kind="event")]
    before = json.dumps(others, sort_keys=True)
    pairs, alone = _pair([pasted], others, NAMES)
    assert pairs == [] and alone == [pasted], why
    if why == "another day":  # each says where else it is, and when
        assert pasted["twin"] == {"name": "Canvas", "due": "2026-12-22", "day": True} and others[0]["twin"] == {"name": "Gradescope", "due": pasted["due"], "day": False}
    else:
        assert json.dumps(others, sort_keys=True) == before and "twin" not in pasted


@pytest.mark.parametrize("theirs, pasted, shown", [
    (NOT_HANDED_IN, HANDED_IN, HANDED_IN), (HANDED_IN, NOT_HANDED_IN, HANDED_IN), ("missing", HANDED_IN, HANDED_IN), (NOT_HANDED_IN, NOTHING, NOT_HANDED_IN),
])
def test_where_a_thing_both_list_stands_is_the_word_of_whichever_says_it_is_handed_in(theirs, pasted, shown):
    others = [canvas_thing("Lab", local(12, 22, 23, 59), state=theirs)]
    _pair([pasted_thing("Lab", local(12, 22, 17), pasted)], others, NAMES)
    assert others[0]["state"] == shown


def test_a_thing_is_paired_once_and_two_pasted_of_one_name_go_to_two_rows():
    others = [canvas_thing("Reading", date(2026, 12, 22))]
    pairs, alone = _pair([pasted_thing("Reading", local(12, 22, 9)), {**pasted_thing("Reading", local(12, 22, 11)), "id": "gradescope:x:2"}], others, NAMES)
    assert len(pairs) == 1 and len(alone) == 1 and others[0]["merged"] == ["gradescope:BIO 201:Reading"]


# ---------------------------------------------------------------- a paste kept, and taken away


def made(tmp_path, **more):
    return Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=School(), now=lambda: LOCAL, **more)


def test_a_paste_is_read_and_shown_first_and_kept_only_when_asked(tmp_path):
    here = made(tmp_path)
    seen = here.paste("gradescope", "BIO 201", TABLE, "canvas")
    assert seen["ok"] is True and seen["found"] == 3 and seen["left"] == ["Lab report 4"] and seen["unread"] == 1 and "listing" not in seen
    assert not (tmp_path / "connections.json").exists() and here.listing()["due"]["items"] == []
    kept = here.paste("gradescope", "BIO 201", TABLE, "canvas", keep=True)
    assert [one["title"] for one in kept["listing"]["due"]["items"]] == ["Quiz 6", "Lab report 3", "Problem set 5"]
    assert all(one["pasted"] == moment(LOCAL) for one in kept["listing"]["due"]["items"])  # when it was pasted, said beside each
    state = kept["listing"]["connections"][2]["state"]
    assert state["connected"] is True and state["pasted"] is True and state["count"] == 3 and state["found"] == "3 assignments"
    assert [list(one) for one in state["lists"]] == [["course", "when", "count", "of"]] and state["lists"][0]["course"] == "BIO 201" and state["lists"][0]["count"] == 3
    assert state["lists"][0]["of"] == "canvas"  # told, so Paste again joins the course it joined before
    saved = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    assert saved["connections"]["gradescope"]["lists"]["BIO 201"]["of"] == "canvas" and "marks" not in saved  # nothing chosen yet: no marks written
    # That what was pasted is never kept as it came is held below, line by line: json writes a tab as \t, so the whole paste was never in the file's text.
    # Pasted again, the course's list is put in place of the old one; another course's stays.
    here.paste("gradescope", "ENGL 110", "Essay\tJan 8", keep=True)
    again = here.paste("gradescope", "BIO 201", "Quiz 6\tDec 22 at 5:00PM", "canvas", keep=True)["listing"]
    assert sorted(one["title"] for one in again["due"]["items"]) == ["Essay", "Quiz 6"]
    # Taken away a course at a time; with none left, nothing of the place is listed.
    left = here.unpaste("gradescope", "BIO 201")
    assert [one["title"] for one in left["due"]["items"]] == ["Essay"] and left["connections"][2]["state"]["connected"] is True
    gone = here.unpaste("gradescope", "ENGL 110")
    assert gone["due"]["items"] == [] and gone["connections"][2]["state"]["connected"] is False
    assert json.loads((tmp_path / "connections.json").read_text(encoding="utf-8")) == {"version": 1, "connections": {}}


@pytest.mark.parametrize("key, course, text, why", [
    ("canvas", "BIO 201", TABLE, NOT_KNOWN), ("nothing", "BIO 201", TABLE, NOT_KNOWN), ("gradescope", "  ", TABLE, NO_COURSE),
    ("gradescope", "BIO 201", " \n ", NOTHING_PASTED), ("gradescope", "BIO 201", "no dates here", gradescope.NOTHING_DATED),
])
def test_a_paste_that_cant_be_taken_is_refused_with_why_and_nothing_is_kept(tmp_path, key, course, text, why):
    here = made(tmp_path)
    assert here.paste(key, course, text, keep=True) == {"ok": False, "why": why}
    assert not (tmp_path / "connections.json").exists()


def test_a_pasted_place_has_no_form_to_connect_with_and_a_paste_reaches_nothing(tmp_path):
    asked = []
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=lambda *told, **more: asked.append(told) or Reply({}), now=lambda: LOCAL)
    assert here.connect("gradescope", "paste", {}) == {"ok": False, "why": PASTE_IT.format(name="Gradescope")}
    here.paste("gradescope", "BIO 201", TABLE, keep=True)
    here.check()
    assert asked == []  # read again on a timer like any place, and nothing is asked of anyone
    assert here.paste("gradescope", "BIO 201", TABLE, of="made up")["ok"] is True and here.paste("gradescope", "BIO 201", TABLE, of="gradescope", keep=True)["ok"] is True
    assert "of" not in here.listing()["due"]["items"][0]  # a place that isn't, or the place itself, is no other place's course


def test_with_canvas_and_a_paste_the_listing_shows_each_thing_once(tmp_path):
    feed = ("BEGIN:VCALENDAR\r\n"
            "BEGIN:VEVENT\r\nUID:event-assignment-3\r\nDTSTART;VALUE=DATE:20261222\r\nSUMMARY:Quiz 6 [BIO 201]\r\nEND:VEVENT\r\n"
            "BEGIN:VEVENT\r\nUID:event-assignment-4\r\nDTSTART;VALUE=DATE:20261217\r\nSUMMARY:Lab report 3 [BIO 201]\r\nEND:VEVENT\r\n"
            "END:VCALENDAR\r\n")
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=lambda url, headers=None, params=None: Reply(text=feed), now=lambda: LOCAL)
    assert here.connect("canvas", "feed", {"link": LINK})["ok"] is True
    seen = here.paste("gradescope", "BIO 201", TABLE, "canvas")
    assert seen["matched"] == [{"title": "Quiz 6", "name": "Canvas"}]
    assert seen["differ"] == [{"title": "Lab report 3", "name": "Canvas", "due": "2026-12-17", "day": True}]
    items = here.paste("gradescope", "BIO 201", TABLE, "canvas", keep=True)["listing"]["due"]["items"]
    by = {(one["source"], one["title"]): one for one in items}
    assert sorted(by) == [("canvas", "Lab report 3"), ("canvas", "Quiz 6"), ("gradescope", "Lab report 3"), ("gradescope", "Problem set 5")]
    quiz = by[("canvas", "Quiz 6")]
    assert quiz["also"] == ["Gradescope"] and quiz["merged"] == ["gradescope:bio201:quiz 6"] and quiz["state"] == NOT_HANDED_IN and quiz["pasted"]
    assert by[("gradescope", "Lab report 3")]["twin"] == {"name": "Canvas", "due": "2026-12-17", "day": True}
    # The calendar's own items are as Canvas wrote them: known by Canvas's own id, so a tick follows a moved date.
    assert quiz["id"] == "canvas:feed:event-assignment-3"


# ---------------------------------------------------------------- Done, in Noir


def test_done_is_ticked_only_on_what_is_listed_kept_beside_the_connections_and_taken_off_again(tmp_path):
    here = made(tmp_path)
    here.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    first = here.listing()["due"]["items"][0]["id"]
    assert here.mark("canvas:made up", True) == {"ok": False, "why": NOT_LISTED, "listing": here.listing()}
    done = here.mark(first, True)
    assert done["ok"] is True and done["listing"]["due"]["items"][0]["ticked"] is True
    saved = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    assert saved["marks"]["done"] == {first: moment(LOCAL)}
    assert TOKEN not in json.dumps(saved)
    assert made(tmp_path).listing()["due"]["items"][0]["ticked"] is True  # kept: a window opened again has it
    assert "ticked" not in here.mark(first, False)["listing"]["due"]["items"][0]
    assert "marks" not in json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))  # nothing chosen any more: the file is as it was


def test_a_tick_on_a_thing_both_list_is_the_rows_own(tmp_path):
    here = made(tmp_path)
    here.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    quiz = next(one for one in here.listing()["due"]["items"] if one["title"] == "Quiz 6")
    when = datetime.fromisoformat(quiz["due"].replace("Z", "+00:00")).astimezone()
    here.paste("gradescope", quiz["course"], f"Quiz 6\t{when:%b} {when.day} at 11:59PM", "canvas", keep=True)
    row = next(one for one in here.listing()["due"]["items"] if one["title"] == "Quiz 6")
    assert row["also"] == ["Gradescope"] and here.mark(row["id"], True)["ok"] is True
    assert next(one for one in here.listing()["due"]["items"] if one["title"] == "Quiz 6")["ticked"] is True


def test_a_tick_made_before_two_places_listed_a_thing_stays_on_the_one_row_and_comes_off_with_it(tmp_path):
    feed = ["BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n"]
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=lambda url, headers=None, params=None: Reply(text=feed[0]), now=lambda: LOCAL)
    here.paste("gradescope", "BIO 201", "Quiz 6\tDec 22 at 5:00PM", "canvas", keep=True)
    assert here.mark("gradescope:bio201:quiz 6", True)["ok"] is True  # ticked while only the pasted list had it
    feed[0] = "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:event-assignment-3\r\nDTSTART;VALUE=DATE:20261222\r\nSUMMARY:Quiz 6 [BIO 201]\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    here.connect("canvas", "feed", {"link": LINK})
    (row,) = here.listing()["due"]["items"]
    assert row["id"] == "canvas:feed:event-assignment-3" and row["merged"] == ["gradescope:bio201:quiz 6"] and row["ticked"] is True
    off = here.mark(row["id"], False)["listing"]["due"]["items"][0]
    assert "ticked" not in off and "marks" not in json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))


def test_ticks_go_with_their_place_and_with_what_it_no_longer_lists(tmp_path):
    school = School()
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=school, now=lambda: LOCAL)
    here.connect("canvas", "token", {"address": BASE, "token": TOKEN})
    ids = [one["id"] for one in here.listing()["due"]["items"]]
    for ident in ids[:2]:
        here.mark(ident, True)
    here.paste("gradescope", "ENGL 110", "Essay\tJan 8", keep=True)
    here.mark("gradescope:engl110:essay", True)
    school.rows = [row for row in school.rows if not (isinstance(row, dict) and f"canvas:{row['plannable_type']}:{row['plannable_id']}" == ids[0])]
    here.check("canvas")  # read again without the first: its tick is kept a while, since one reading can leave a thing out
    assert set(json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["done"]) == {ids[0], ids[1], "gradescope:engl110:essay"}
    later = Connections(path=tmp_path / "connections.json", keys=here._keys, get=school, now=lambda: LOCAL + timedelta(days=KEPT_GONE_DAYS + 1))
    later.check("canvas")  # and goes once the thing has been gone that long
    assert ids[0] not in json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["done"]
    here = Connections(path=tmp_path / "connections.json", keys=here._keys, get=school, now=lambda: LOCAL)
    here.disconnect("canvas")
    assert set(json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["done"]) == {"gradescope:engl110:essay"}
    here.unpaste("gradescope", "ENGL 110")
    assert json.loads((tmp_path / "connections.json").read_text(encoding="utf-8")) == {"version": 1, "connections": {}}


def test_only_so_many_ticks_are_kept_the_oldest_going_first(tmp_path):
    clock = [LOCAL]
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), now=lambda: clock[0])
    for course in ("BIO 201", "MATH 240", "ENGL 110"):  # one list holds at most so many, so three of them are more than the ticks kept
        here.paste("gradescope", course, "\n".join(f"Problem {n}\tJan 8" for n in range(gradescope.MAX_ITEMS)), keep=True)
    ids = [one["id"] for one in here.listing()["due"]["items"]]
    assert len(ids) == 3 * gradescope.MAX_ITEMS > MAX_MARKS
    early = MAX_MARKS - 4  # most were ticked before: each press lists everything again, and 600 of them took half a minute
    kept = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    kept["marks"] = {"done": {ident: moment(LOCAL + timedelta(seconds=at)) for at, ident in enumerate(ids[:early])}}
    (tmp_path / "connections.json").write_text(json.dumps(kept), encoding="utf-8")
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), now=lambda: clock[0])
    ids = ids[:MAX_MARKS + 8]
    for at, ident in enumerate(ids[early:], early):
        clock[0] = LOCAL + timedelta(seconds=at)
        here.mark(ident, True)
    kept = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["done"]
    assert len(kept) == MAX_MARKS and set(kept) == set(ids[-MAX_MARKS:])


# ---------------------------------------------------------------- a class that repeats


def meetings(n, title="Lecture", course="BIO 201"):
    return "".join(f"BEGIN:VEVENT\r\nUID:event-calendar-event-{course}{title}{at}\r\nDTSTART:2026122{at}T180000Z\r\nSUMMARY:{title} [{course}]\r\nEND:VEVENT\r\n" for at in range(n))


def calendar(tmp_path, body):
    feed = f"BEGIN:VCALENDAR\r\n{body}END:VCALENDAR\r\n"
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=lambda url, headers=None, params=None: Reply(text=feed), now=lambda: LOCAL)
    assert here.connect("canvas", "feed", {"link": LINK})["ok"] is True
    return here


def test_calendar_events_of_one_name_in_one_course_are_offered_once_there_are_enough_and_never_assignments(tmp_path):
    numbered = "".join(f"BEGIN:VEVENT\r\nUID:event-assignment-{at}\r\nDTSTART:2026122{at}T180000Z\r\nSUMMARY:Lab [BIO 201]\r\nEND:VEVENT\r\n" for at in range(4))
    here = calendar(tmp_path, meetings(REPEATS) + meetings(REPEATS - 1, "Office hours") + meetings(REPEATS, course="MATH 240") + numbered)
    assert here.listing()["due"]["repeats"] == [{"source": "canvas", "name": "Canvas", "course": "BIO 201", "title": "Lecture", "count": REPEATS},
                                                {"source": "canvas", "name": "Canvas", "course": "MATH 240", "title": "Lecture", "count": REPEATS}]


def test_a_series_hidden_from_home_is_marked_kept_and_shown_again_on_purpose(tmp_path):
    assignment = "BEGIN:VEVENT\r\nUID:event-assignment-9\r\nDTSTART;VALUE=DATE:20261223\r\nSUMMARY:Lecture [BIO 201]\r\nEND:VEVENT\r\n"
    here = calendar(tmp_path, meetings(4) + meetings(4, "Exam review") + assignment)
    hid = here.series("canvas", "BIO 201", "Lecture", "hide")["listing"]["due"]
    assert hid["hidden"] == [{"source": "canvas", "name": "Canvas", "course": "BIO 201", "title": "Lecture", "count": 4}]
    assert all(one.get("hidden") is True for one in hid["items"] if one["title"] == "Lecture" and one["kind"] == "event")
    assert not any(one.get("hidden") for one in hid["items"] if one["title"] != "Lecture" or one["kind"] != "event")  # a thing to hand in of that name is never hidden
    assert [one["title"] for one in hid["repeats"]] == ["Exam review"]
    assert made(tmp_path).listing()["due"]["hidden"][0]["count"] == 4  # kept: a window opened again has it, with nothing read
    kept = here.series("canvas", "BIO 201", "Exam review", "keep")["listing"]["due"]
    assert kept["repeats"] == []  # kept on purpose: not offered again
    shown = here.series("canvas", "BIO 201", "Lecture", "show")["listing"]["due"]
    assert shown["hidden"] == [] and shown["repeats"] == [] and not any(one.get("hidden") for one in shown["items"])
    assert json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["kept"] == [["canvas", "BIO 201", "Exam review"], ["canvas", "BIO 201", "Lecture"]]
    assert here.series("nowhere", "BIO 201", "Lecture", "hide")["ok"] is False and here.series("canvas", "BIO 201", "", "hide")["ok"] is False
    assert here.series("canvas", "BIO 201", "Lecture", "delete")["ok"] is False
    here.disconnect("canvas")  # a place's choices go with it
    assert json.loads((tmp_path / "connections.json").read_text(encoding="utf-8")) == {"version": 1, "connections": {}}


def test_a_file_whose_marks_were_changed_by_hand_does_not_stop_the_window(tmp_path):
    (tmp_path / "connections.json").write_text(json.dumps({"version": 1, "connections": {}, "marks": {"done": {"a": 1, "b": "x"}, "hidden": [["a"], ["a", "b", "c"], "x"], "kept": "no"}}), encoding="utf-8")
    here = made(tmp_path)
    assert here._marks == {"done": {"b": "x"}, "hidden": [["a", "b", "c"]], "kept": [], "ignored": {}, "sorts": {}, "whole": [], "shares": {}, "placed": {}, "sites": [], "dates": {}, "gone": {}, "away": []}
    (tmp_path / "connections.json").write_text(json.dumps({"version": 1, "connections": {"gradescope": {"way": "paste", "lists": "no", "items": []}}, "marks": []}), encoding="utf-8")
    assert made(tmp_path).listing()["connections"][2]["state"]["lists"] == []


def test_a_practice_run_reads_a_paste_and_keeps_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    here = Connections(practice=True, now=lambda: LOCAL)
    assert here.paste("gradescope", "BIO 201", TABLE, keep=True)["found"] == 3
    here.mark(here.listing()["due"]["items"][0]["id"], True)
    here.connect("canvas", "feed", {"link": LINK})
    assert here.listing()["due"]["repeats"][0]["title"] == "Lecture"  # the practice calendar's class that meets six times
    here.series("canvas", "BIO 201", "Lecture", "hide")
    assert list(tmp_path.iterdir()) == [] and not connections_path().exists()  # nor where Noir keeps its data


# ---------------------------------------------------------------- what the review of step 5 found (each failed before it was put right)


@pytest.mark.parametrize("written, title, due", [
    ("Reading Quiz - Dec 21\tNo Submission\tDec 21\tDec 22 at 9:00AM", "Reading Quiz - Dec 21", local(12, 22, 9)),  # a date in a name is part of the name
    ("Midterm 1 (Oct 15)\tNo Submission\tOct 1 at 9:00AM\tOct 15 at 11:59PM", "Midterm 1 (Oct 15)", local(10, 15, 23, 59)),
    ("HW 3 (due Jan 10)\tNo Submission\tJan 2\tJan 12 at 11:59PM", "HW 3 (due Jan 10)", local(1, 12, 23, 59, 2027)),
    ("Grammar 3 worksheet\tNo Submission\tDec 15\tDec 22 at 11:59PM", "Grammar 3 worksheet", local(12, 22, 23, 59)),  # "mar 3" inside a word is no date
    ("HW 3 (due Jan 10)", "HW 3", date(2027, 1, 10)),  # a name with nothing after it: its own cell is all there is, read for its date
])
def test_a_date_written_in_an_assignments_name_is_part_of_the_name(written, title, due):
    (one,) = gradescope.read_list(written, "BIO 201", LOCAL)["items"]
    assert (one["title"], one["due"]) == (title, item("x", "y", "z", due)["due"])


def test_names_and_courses_in_any_script_are_told_apart_and_a_tick_stays_with_what_it_was_put_on(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "알고리즘", "HW 1\tDec 22 at 5:00PM", keep=True)
    here.paste("gradescope", "운영체제", "HW 1\tDec 22 at 5:00PM", keep=True)
    first = next(one for one in here.listing()["due"]["items"] if one["course"] == "알고리즘")
    here.mark(first["id"], True)
    assert {one["course"]: bool(one.get("ticked")) for one in here.listing()["due"]["items"]} == {"알고리즘": True, "운영체제": False}
    here.paste("gradescope", "자료구조", "과제 1\tDec 22 at 5:00PM\n퀴즈 1\tDec 23 at 5:00PM", keep=True)
    quiz = next(one for one in here.listing()["due"]["items"] if one["title"] == "퀴즈 1")
    here.mark(quiz["id"], True)
    here.paste("gradescope", "자료구조", "퀴즈 1\tDec 23 at 5:00PM\n과제 1\tDec 22 at 5:00PM", keep=True)  # pasted again in another order
    assert {one["title"]: bool(one.get("ticked")) for one in here.listing()["due"]["items"] if one["course"] == "자료구조"} == {"과제 1": False, "퀴즈 1": True}


def test_a_tick_on_one_of_two_of_a_name_never_moves_to_the_other_when_the_list_is_pasted_again(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "BIO 201", "Reading quiz\tDec 22 at 5:00PM\nReading quiz\tDec 29 at 5:00PM", keep=True)
    ticked = next(one for one in here.listing()["due"]["items"] if one["due"] == item("x", "y", "z", local(12, 22, 17))["due"])
    here.mark(ticked["id"], True)
    here.paste("gradescope", "BIO 201", "Reading quiz\tDec 20 at 5:00PM\nReading quiz\tDec 22 at 5:00PM\nReading quiz\tDec 29 at 5:00PM", keep=True)
    shown = {one["due"]: bool(one.get("ticked")) for one in here.listing()["due"]["items"]}
    assert shown == {item("x", "y", "z", local(12, 20, 17))["due"]: False, item("x", "y", "z", local(12, 22, 17))["due"]: True, item("x", "y", "z", local(12, 29, 17))["due"]: False}


def test_a_course_written_two_ways_is_one_course(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "bio 201", "Quiz 6\tDec 22 at 5:00PM", keep=True)
    again = here.paste("gradescope", "BIO 201", "Quiz 6\tDec 22 at 5:00PM\nQuiz 7\tDec 29 at 5:00PM", "canvas", keep=True)["listing"]
    assert sorted(one["title"] for one in again["due"]["items"]) == ["Quiz 6", "Quiz 7"]  # put in place of the old list, not beside it
    assert [one["course"] for one in again["connections"][2]["state"]["lists"]] == ["BIO 201"]
    assert here.unpaste("gradescope", "bio 201")["due"]["items"] == []  # and taken away by either spelling
    pairs, alone = _pair([pasted_thing("HW 3", local(12, 22, 17), course="bio  201", of="")], [canvas_thing("HW 3", date(2026, 12, 22))], NAMES)
    assert len(pairs) == 1 and alone == []  # a course typed by hand pairs with the place's own spelling of it


@pytest.mark.parametrize("one, other", [("HW 1.2", "HW 12"), ("Lab 1-1", "Lab 11"), ("Lab 1 2", "Lab 12")])
def test_names_whose_numbers_differ_are_never_one_thing(one, other):
    pairs, alone = _pair([pasted_thing(one, local(12, 22, 17), HANDED_IN)], [canvas_thing(other, date(2026, 12, 22), state=NOT_HANDED_IN)], NAMES)
    assert pairs == [] and len(alone) == 1


def test_names_that_differ_only_in_how_they_are_written_are_still_one_thing():
    for one, other in [("hw3", "HW 3"), ("HW-3", "HW 3"), ("Lab Report 3", "lab report 3!")]:
        assert len(_pair([pasted_thing(one, local(12, 22, 17))], [canvas_thing(other, date(2026, 12, 22))], NAMES)[0]) == 1


def test_where_else_a_thing_is_is_said_only_between_one_and_one(tmp_path):
    canvas = [canvas_thing("Reading response", local(12, 22, 23, 59))]
    pasted = [pasted_thing("Reading response", local(12, 15, 23, 59), HANDED_IN), {**pasted_thing("Reading response", local(12, 22, 23, 59)), "id": "gradescope:x:2"}]
    pairs, alone = _pair(pasted, canvas, NAMES)
    assert len(pairs) == 1 and "twin" not in canvas[0] and len(alone) == 1 and "twin" not in alone[0]  # the one of the 22nd is one row; the 15th is another thing
    canvas = [canvas_thing("Reading", local(12, 22, 23, 59)), canvas_thing("Reading", local(12, 29, 23, 59))]
    _, alone = _pair([pasted_thing("Reading", local(12, 15, 23, 59))], canvas, NAMES)
    assert "twin" not in alone[0] and not any("twin" in one for one in canvas)  # which of two it would be is not known: nothing said


def test_a_pasted_thing_long_past_is_listed_no_longer_than_another_places_would_be(tmp_path):
    here = made(tmp_path)
    old = "Homework 0\tNo Submission\tAug 25\tSep 1 at 11:59PM\n"
    seen = here.paste("gradescope", "BIO 201", old + "Quiz 6\tNo Submission\tDec 15\tDec 22 at 5:00PM", keep=True)
    assert seen["found"] == 1 and seen["old"] == 1  # found to list, and one said to be too old to list
    assert [one["title"] for one in seen["listing"]["due"]["items"]] == ["Quiz 6"]
    assert seen["listing"]["connections"][2]["state"]["lists"][0]["count"] == 1  # the card counts what is listed
    assert len(seen["listing"]["connections"][2]["state"]["lists"]) == 1 and seen["listing"]["connections"][2]["state"]["count"] == 2  # all of it kept, for its year


def test_a_tick_on_a_row_both_list_stays_on_the_pasted_thing_when_the_other_place_no_longer_lists_it(tmp_path):
    feed = ["BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:event-assignment-3\r\nDTSTART;VALUE=DATE:20261222\r\nSUMMARY:Quiz 6 [BIO 201]\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"]
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=lambda url, headers=None, params=None: Reply(text=feed[0]), now=lambda: LOCAL)
    here.connect("canvas", "feed", {"link": LINK})
    here.paste("gradescope", "BIO 201", "Quiz 6\tNo Submission\tDec 15\tDec 22 at 5:00PM", "canvas", keep=True)
    (row,) = here.listing()["due"]["items"]
    here.mark(row["id"], True)
    feed[0] = "BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n"  # Canvas no longer lists it, as when its date leaves the weeks Noir asks about
    here.check("canvas")
    (left,) = here.listing()["due"]["items"]
    assert left["source"] == "gradescope" and left["ticked"] is True  # still the user's own word


@pytest.mark.parametrize("kept", [
    {"id": "gradescope:x", "title": "Quiz 6", "course": "BIO 201", "due": "2026-12-23T01:00:00Z", "day": False, "state": ""},  # no place it came from
    {"id": "gradescope:x", "source": "gradescope", "title": "Quiz 6", "course": "BIO 201", "due": "tomorrow", "day": False, "state": ""},  # no date to read
    {"id": "gradescope:x", "source": "canvas", "title": "Quiz 6", "course": "BIO 201", "due": "2026-12-23T01:00:00Z", "day": False, "state": ""},  # another place's
])
def test_a_kept_thing_changed_by_hand_so_it_cant_be_read_is_passed_over(tmp_path, kept):
    (tmp_path / "connections.json").write_text(json.dumps({"version": 1, "connections": {"gradescope": {"way": "paste", "lists": {"BIO 201": {}}, "items": [
        kept, {"id": "gradescope:y", "source": "gradescope", "title": "Quiz 7", "course": "BIO 201", "due": "2026-12-30T01:00:00Z", "day": False, "state": ""}]}}}), encoding="utf-8")
    assert [one["title"] for one in made(tmp_path).listing()["due"]["items"]] == ["Quiz 7"]


def test_what_was_pasted_is_never_kept_as_it_came(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "BIO 201", TABLE, "canvas", keep=True)
    saved = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    kept = saved["connections"]["gradescope"]
    assert set(kept["lists"]["BIO 201"]) == {"when", "count", "of"}  # when, how many and for which place: never the text
    assert all(set(one) <= {"id", "source", "title", "course", "due", "day", "kind", "link", "state", "of", "pasted"} for one in kept["items"])
    lines = [line for line in TABLE.splitlines() if "\t" in line]
    assert not any(line in value for line in lines for one in kept["items"] for value in one.values() if isinstance(value, str))


def test_a_practice_run_writes_nothing_where_noir_keeps_its_data(tmp_path):
    from concierge.noir import data_dir
    before = sorted(str(path) for path in data_dir().rglob("*")) if data_dir().exists() else []
    here = Connections(practice=True, now=lambda: LOCAL)
    here.paste("gradescope", "BIO 201", TABLE, keep=True)
    here.mark(here.listing()["due"]["items"][0]["id"], True)
    here.series("canvas", "BIO 201", "Lecture", "hide")
    assert (sorted(str(path) for path in data_dir().rglob("*")) if data_dir().exists() else []) == before


def test_a_pasted_place_is_never_read_on_a_timer_and_says_no_trouble(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "BIO 201", TABLE, keep=True)
    told = here.check()
    gradescope_source = next(one for one in told["due"]["sources"] if one["key"] == "gradescope")
    assert gradescope_source["error"] == "" and told["connections"][2]["state"]["error"] == ""


def test_ticks_on_what_a_list_no_longer_holds_go_when_it_is_pasted_again_or_one_courses_list_is_removed(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "BIO 201", "Quiz 6\tDec 22 at 5:00PM\nQuiz 7\tDec 29 at 5:00PM", keep=True)
    here.paste("gradescope", "ENGL 110", "Essay\tJan 8", keep=True)
    for one in here.listing()["due"]["items"]:
        here.mark(one["id"], True)
    marks = lambda: set(json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["done"])  # noqa: E731
    here.paste("gradescope", "BIO 201", "Quiz 7\tDec 29 at 5:00PM", keep=True)  # Quiz 6 is no longer on it
    assert marks() == {"gradescope:bio201:quiz 7", "gradescope:engl110:essay"}
    here.unpaste("gradescope", "ENGL 110")
    assert marks() == {"gradescope:bio201:quiz 7"}


def test_a_course_named_with_odd_spaces_is_one_list(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "BIO  201 ", "Quiz 6\tDec 22 at 5:00PM", keep=True)
    again = here.paste("gradescope", "BIO 201", "Quiz 6\tDec 22 at 5:00PM", keep=True)["listing"]
    assert [one["title"] for one in again["due"]["items"]] == ["Quiz 6"] and [one["course"] for one in again["connections"][2]["state"]["lists"]] == ["BIO 201"]
    assert here.unpaste("gradescope", "BIO 201")["due"]["items"] == []


def test_a_fault_in_reading_a_paste_is_said_plainly(tmp_path, monkeypatch):
    from dataclasses import replace
    from concierge.connections import NOT_READ_PASTE
    def breaks(*told):
        raise KeyError("a fault")
    monkeypatch.setitem(CATALOG, "gradescope", replace(CATALOG["gradescope"], paste=breaks))
    assert made(tmp_path).paste("gradescope", "BIO 201", TABLE, keep=True) == {"ok": False, "why": NOT_READ_PASTE}


@pytest.mark.parametrize("status", ["Submitted", "Graded", "Late Submission", "Submission received", "8.5 / 10.0"])
def test_every_word_gradescope_has_for_handed_in_is_read_as_handed_in(status):
    (one,) = gradescope.read_list(f"Lab 2\t{status}\tDec 1\tDec 22 at 5:00PM", "BIO 201", LOCAL)["items"]
    assert one["state"] == HANDED_IN


def test_only_so_many_series_are_kept_the_oldest_going_first(tmp_path):
    from concierge.connections import MAX_RULES
    here = made(tmp_path)
    for n in range(MAX_RULES + 5):
        here.series("canvas", "BIO 201", f"Class {n}", "hide")
    hidden = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["hidden"]
    assert len(hidden) == MAX_RULES and hidden[0] == ["canvas", "BIO 201", "Class 5"]


def test_only_so_many_names_with_no_date_are_said_and_all_are_counted(tmp_path):
    seen = made(tmp_path).paste("gradescope", "BIO 201", "Quiz 6\tDec 22 at 5:00PM\n" + "\n".join(f"Reading {n}\tNo Submission" for n in range(7)))
    assert seen["left"] == [f"Reading {n}" for n in range(gradescope.MAX_LEFT)] and seen["unread"] == 7


def test_a_name_alone_in_its_cell_holds_no_date_inside_a_word():
    read = gradescope.read_list("Grammar 3 worksheet\nEssay\tJan 8", "ENGL 110", LOCAL)
    assert [one["title"] for one in read["items"]] == ["Essay"] and read["left"] == ["Grammar 3 worksheet"]  # no "mar 3": it has no due date at all


def test_a_course_is_kept_as_it_is_listed_its_spaces_closed_and_cut_to_length(tmp_path):
    from concierge.connections.shape import MAX_COURSE
    here = made(tmp_path)
    first = here.paste("gradescope", "BIO  201 ", "Quiz 6\tDec 22 at 5:00PM", keep=True)["listing"]
    assert [one["course"] for one in first["connections"][2]["state"]["lists"]] == ["BIO 201"]
    long = "Introduction to " + "very " * 40 + "long names"
    for _ in range(2):
        here.paste("gradescope", long, "Essay\tJan 8", keep=True)
    listed = here.listing()
    assert [one["title"] for one in listed["due"]["items"] if one["course"] != "BIO 201"] == ["Essay"]  # pasted twice, listed once
    assert len(listed["connections"][2]["state"]["lists"]) == 2 and all(len(one["course"]) <= MAX_COURSE for one in listed["connections"][2]["state"]["lists"])


# ---------------------------------------------------------------- the second review (21 December 2026)


def feed_of(*events):
    """A calendar link's file, each assignment as Canvas writes one due at 23:59: a day with no time."""
    return "BEGIN:VCALENDAR\r\n" + "".join(f"BEGIN:VEVENT\r\nUID:event-assignment-{uid}\r\nDTSTART;VALUE=DATE:{day}\r\nSUMMARY:{title} [{course}]\r\nEND:VEVENT\r\n"
                                           for uid, title, day, course in events) + "END:VCALENDAR\r\n"


def moving(tmp_path, feed, clock):
    """A calendar link whose file and clock the test changes, as days pass and an instructor moves things."""
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=lambda url, headers=None, params=None: Reply(text=feed[0]), now=lambda: clock[0])
    assert here.connect("canvas", "feed", {"link": LINK})["ok"] is True
    return here


def due_of(when):
    return item("x", "y", "z", when)["due"]


def test_the_preview_says_only_what_will_be_listed_and_counts_only_that(tmp_path):
    here = moving(tmp_path, [feed_of((1, "Reading response", "20261222", "BIO 201"))], [LOCAL])
    text = "Reading response\tSubmitted\tNov 20\tNov 24 at 11:59PM\nReading response\tNo Submission\tDec 10\tDec 15 at 11:59PM"
    seen = here.paste("gradescope", "BIO 201", text, "canvas")
    assert seen["found"] == 1 and seen["old"] == 1 and [one["due"] for one in seen["items"]] == [due_of(local(12, 15, 23, 59))]
    assert seen["differ"] == [{"title": "Reading response", "name": "Canvas", "due": "2026-12-22", "day": True}]  # one and one, as it will be listed
    kept = here.paste("gradescope", "BIO 201", text, "canvas", keep=True)
    assert kept["found"] == 1 and kept["listing"]["connections"][2]["state"]["lists"][0]["count"] == 1
    assert len([one for one in kept["listing"]["due"]["items"] if one.get("twin")]) == 2  # what the preview said is what is shown


def test_a_course_typed_with_or_without_its_space_is_one_course_and_keeps_its_ticks(tmp_path):
    here = made(tmp_path)
    text = "Quiz 6\tDec 22 at 5:00PM\nQuiz 7\tDec 29 at 5:00PM"
    here.paste("gradescope", "BIO201", text, keep=True)
    for one in here.listing()["due"]["items"]:
        here.mark(one["id"], True)
    again = here.paste("gradescope", "BIO 201", text, "canvas", keep=True)["listing"]
    assert [one["course"] for one in again["connections"][2]["state"]["lists"]] == ["BIO 201"]
    assert {one["title"]: one.get("ticked") for one in again["due"]["items"]} == {"Quiz 6": True, "Quiz 7": True}


def test_courses_that_differ_by_more_than_capitals_and_spaces_are_two_courses(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "Intro to C", "Lab 1\tDec 22 at 5:00PM", keep=True)
    here.paste("gradescope", "Intro to C++", "Lab 1\tDec 22 at 5:00PM", keep=True)
    listed = here.listing()["due"]["items"]
    assert sorted(one["course"] for one in listed) == ["Intro to C", "Intro to C++"] and len({one["id"] for one in listed}) == 2
    here.mark(listed[0]["id"], True)
    assert sum(bool(one.get("ticked")) for one in here.listing()["due"]["items"]) == 1  # a tick on one is not on the other
    assert [one["course"] for one in here.unpaste("gradescope", "Intro to C")["due"]["items"]] == ["Intro to C++"]
    pairs, alone = _pair([pasted_thing("Lab 1", local(12, 22, 17), HANDED_IN, course="Programming in C", of="")],
                         [canvas_thing("Lab 1", date(2026, 12, 22), course="Programming in C++")], NAMES)
    assert pairs == [] and len(alone) == 1  # another course's work is never said to be handed in


@pytest.mark.parametrize("moved", ["", "20261219"])  # taken off the calendar, or given a day more
def test_a_tick_made_before_a_paste_joined_its_row_stays_on_the_pasted_thing(tmp_path, moved):
    feed = [feed_of((3, "Lab report 3", "20261218", "BIO 201"))]
    here = moving(tmp_path, feed, [LOCAL])
    (row,) = here.listing()["due"]["items"]
    here.mark(row["id"], True)  # ticked on the calendar's row, before any list was pasted
    here.paste("gradescope", "BIO 201", "Lab report 3\tNo Submission\tDec 10\tDec 18 at 11:59PM", "canvas", keep=True)
    feed[0] = feed_of((3, "Lab report 3", moved, "BIO 201")) if moved else feed_of()
    here.check("canvas")
    pasted = next(one for one in here.listing()["due"]["items"] if one["source"] == "gradescope")
    assert pasted.get("ticked") is True


def test_every_places_things_leave_the_list_on_the_same_day_read_again_or_not(tmp_path):
    clock = [LOCAL]
    here = moving(tmp_path, [feed_of((5, "Lab 3", "20261205", "BIO 201"))], clock)
    here.paste("gradescope", "BIO 201", "Lab 3\tSubmitted\tDec 1\tDec 5 at 11:59PM", "canvas", keep=True)
    (row,) = here.listing()["due"]["items"]
    assert row["source"] == "canvas" and row["state"] == HANDED_IN  # the paste's word, on the row both list
    clock[0] = local(12, 20, 0, 30)  # past midnight, before the calendar is read again
    assert here.listing()["due"]["items"] == []  # gone from both at once: never the calendar's alone, with the paste's word gone


@pytest.mark.parametrize("hour", range(0, 24, 3))
def test_canvas_is_asked_from_a_day_before_the_first_day_listed_here(tmp_path, hour):
    now = datetime(2026, 12, 20, hour, 10, tzinfo=timezone.utc)
    school = School()
    Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=school, now=lambda: now).connect("canvas", "token", {"address": BASE, "token": TOKEN})
    asked = next(one["params"] for one in school.asked if one["url"].endswith("/planner/items"))
    here = now.astimezone().date()
    assert asked["start_date"] == (here - timedelta(days=gradescope_back() + 1)).isoformat()
    assert asked["end_date"] == (here + timedelta(days=canvas_ahead() + 1)).isoformat()


def gradescope_back():
    from concierge.connections import canvas
    return canvas.BACK_DAYS


def canvas_ahead():
    from concierge.connections import canvas
    return canvas.AHEAD_DAYS


@pytest.mark.parametrize("odd", [
    {"course": ["BIO 201"]}, {"course": {"name": "BIO 201"}}, {"due": "1969-12-31T01:00:00Z"}, {"due": "9999-12-31T23:00:00Z"},
    {"due": "1900-01-01", "day": True}, {"merged": 5}, {"also": "x"}, {"of": ["canvas"]}, {"pasted": 7}, {"day": "yes"}, {"twin": 3}, {"ticked": "no"},
])
def test_a_kept_thing_changed_by_hand_in_any_field_never_stops_the_window(tmp_path, odd):
    good = {"id": "gradescope:bio 201:quiz 7", "source": "gradescope", "title": "Quiz 7", "course": "BIO 201", "due": "2026-12-30T01:00:00Z", "day": False, "state": ""}
    (tmp_path / "connections.json").write_text(json.dumps({"version": 1, "connections": {"gradescope": {"way": "paste", "lists": {"BIO 201": {"when": 5, "count": "x", "of": 2}}, "items": [
        {**good, "id": "gradescope:bio 201:quiz 6", "title": "Quiz 6", **odd}, good]}}}), encoding="utf-8")
    here = made(tmp_path)  # opens
    told = here.listing()
    assert "Quiz 7" in [one["title"] for one in told["due"]["items"]]
    # The odd thing itself: a field a listing works out is set aside and the thing listed; any other odd field passes it over.
    worked_out = set(odd) <= {"merged", "also", "twin", "ticked"}
    assert ("Quiz 6" in [one["title"] for one in told["due"]["items"]]) is worked_out
    assert told["connections"][2]["state"]["lists"] == [{"course": "BIO 201", "when": "", "count": 0, "of": ""}]
    assert here.paste("gradescope", "BIO 201", "Quiz 8\tDec 30 at 5:00PM", keep=True)["ok"] is True
    assert here.unpaste("gradescope", "BIO 201")["due"]["items"] == []


def test_a_date_years_away_from_any_term_is_no_date(tmp_path):
    seen = made(tmp_path).paste("gradescope", "BIO 201", "Essay\tDec 15, 1969\nQuiz 6\tDec 22 at 5:00PM\nFar\tJan 1, 9999", keep=True)
    assert seen["ok"] is True and [one["title"] for one in seen["listing"]["due"]["items"]] == ["Quiz 6"] and seen["left"] == ["Essay", "Far"]


@pytest.mark.parametrize("written, title, state, due", [
    ("Quiz 6\tNo Submission\tDec 15 at 9:00 AMDec 22 at 11:59 PM", "Quiz 6", NOT_HANDED_IN, local(12, 22, 23, 59)),  # a space before AM, then the next date
    ("Quiz 6\nNo SubmissionDec 15 at 9:00AM\nDec 22 at 11:59PM", "Quiz 6", NOT_HANDED_IN, local(12, 22, 23, 59)),  # a status run into a date
    ("Quiz 6\tReleasedDec 15\tDueDec 22 at 5:00PM", "Quiz 6", NOTHING, local(12, 22, 17)),  # a label run into a month
    ("Grammar 3 worksheet\tDec 22 at 5:00PM", "Grammar 3 worksheet", NOTHING, local(12, 22, 17)),  # a month inside a word is none
    ("GRAMMAR 3\tNo Submission\tDec 15\tDec 22 at 5:00PM", "GRAMMAR 3", NOT_HANDED_IN, local(12, 22, 17)),
])
def test_dates_run_into_the_words_before_them_are_still_read(written, title, state, due):
    (one,) = gradescope.read_list(written, "BIO 201", LOCAL)["items"]
    assert (one["title"], one["state"], one["due"]) == (title, state, due_of(due))


@pytest.mark.parametrize("sep", ["\n", "\t"])  # a cell to a line, or a row to a line
def test_an_assignment_named_by_a_date_or_a_number_is_one_of_its_own(sep):
    rows = [["Lab 1", "Submitted", "Dec 1", "Dec 8 at 11:59PM"], ["12/15", "No Submission", "Dec 10", "Dec 15 at 11:59PM"],
            ["Dec 17", "No Submission", "Dec 12", "Dec 17 at 11:59PM"], ["1.2", "Submitted", "Dec 12", "Dec 18 at 11:59PM"]]
    read = gradescope.read_list("\n".join(sep.join(row) for row in rows), "BIO 201", LOCAL)
    assert [(one["title"], one["state"], one["due"]) for one in read["items"]] == [
        ("Lab 1", HANDED_IN, due_of(local(12, 8, 23, 59))), ("12/15", NOT_HANDED_IN, due_of(local(12, 15, 23, 59))),
        ("Dec 17", NOT_HANDED_IN, due_of(local(12, 17, 23, 59))), ("1.2", HANDED_IN, due_of(local(12, 18, 23, 59)))] and read["left"] == []


def test_a_status_after_the_dates_still_belongs_to_the_name_before_them():
    (one,) = gradescope.read_list("Lab 1\nDec 1\nDec 8 at 11:59PM\nSubmitted", "BIO 201", LOCAL)["items"]
    assert (one["title"], one["state"], one["due"]) == ("Lab 1", HANDED_IN, due_of(local(12, 8, 23, 59)))


def test_two_of_one_name_on_one_day_are_known_by_their_times(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "BIO 201", "Pre-lab quiz\tDec 22 at 9:00AM\nPre-lab quiz\tDec 22 at 5:00PM", keep=True)
    morning = next(one for one in here.listing()["due"]["items"] if one["due"] == due_of(local(12, 22, 9)))
    here.mark(morning["id"], True)
    here.paste("gradescope", "BIO 201", "Pre-lab quiz\tDec 22 at 5:00PM\nPre-lab quiz\tDec 22 at 9:00AM", keep=True)  # pasted again in another order
    assert {one["due"]: bool(one.get("ticked")) for one in here.listing()["due"]["items"]} == {due_of(local(12, 22, 9)): True, due_of(local(12, 22, 17)): False}


def test_the_first_day_listed_is_two_weeks_back_to_the_day(tmp_path):
    seen = made(tmp_path).paste("gradescope", "BIO 201", "On the edge\tDec 5 at 11:00PM\nA day before\tDec 4 at 11:00PM", keep=True)
    assert [one["title"] for one in seen["listing"]["due"]["items"]] == ["On the edge"] and seen["old"] == 1 and seen["back"] == 14


def test_where_else_a_thing_is_is_said_only_when_each_place_has_one_of_that_name():
    canvas = [canvas_thing("Reading response", date(2026, 12, 22))]
    pasted = [pasted_thing("Reading response", local(12, 15, 23, 59)), {**pasted_thing("Reading response", local(12, 29, 23, 59)), "id": "gradescope:x:2"}]
    _, alone = _pair(pasted, canvas, NAMES)
    assert not any("twin" in one for one in alone + canvas)  # two pasted of a name and one listed: which would be which isn't known
    canvas = [canvas_thing("Reading response", date(2026, 12, 22)), {**canvas_thing("Reading response", date(2026, 12, 29)), "id": "canvas:y"}]
    pasted = [pasted_thing("Reading response", local(12, 15, 23, 59), HANDED_IN), {**pasted_thing("Reading response", local(12, 22, 23, 59)), "id": "gradescope:x:2"}]
    pairs, alone = _pair(pasted, canvas, NAMES)
    assert len(pairs) == 1 and not any("twin" in one for one in alone + canvas)  # a weekly one: the weeks left over are other assignments


def test_nothing_of_the_paste_as_it_came_is_anywhere_in_the_file(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "BIO 201", TABLE, "canvas", keep=True)
    here.mark(here.listing()["due"]["items"][0]["id"], True)

    def strings(value):
        if isinstance(value, dict):
            return [one for key, kept in value.items() for one in [key, *strings(kept)]]
        if isinstance(value, list):
            return [one for kept in value for one in strings(kept)]
        return [value] if isinstance(value, str) else []
    every = strings(json.loads((tmp_path / "connections.json").read_text(encoding="utf-8")))
    assert not any("\t" in one or "\n" in one for one in every)
    assert not any(cell in one for one in every for cell in ("No Submission", "Submitted", "8.5 / 10.0", "Dec 15 at 9:00AM", "Late Due Date", "Due (PST)"))


def test_a_courses_list_removed_by_another_spelling_takes_its_things_and_leaves_the_others(tmp_path):
    here = made(tmp_path)
    here.paste("gradescope", "BIO 201", "Quiz 6\tDec 22 at 5:00PM", keep=True)
    here.paste("gradescope", "ENGL 110", "Essay\tJan 8", keep=True)
    left = here.unpaste("gradescope", "bio201")
    assert [one["title"] for one in left["due"]["items"]] == ["Essay"] and [one["course"] for one in left["connections"][2]["state"]["lists"]] == ["ENGL 110"]


def test_ticks_made_under_an_earlier_builds_names_follow_their_things_when_the_list_is_pasted_again(tmp_path):
    def old(ident, title, when):
        return {"id": f"gradescope:engl 110:{ident}", "source": "gradescope", "title": title, "course": "ENGL 110", "due": due_of(when), "day": False,
                "kind": "assignment", "link": "", "state": NOT_HANDED_IN, "pasted": moment(LOCAL)}
    items = [old("reading response", "Reading response", local(12, 22, 23, 59)), old("reading response:2", "Reading response", local(12, 29, 23, 59)),
             old("reading quiz", "Reading quiz", local(12, 21, 9)), old("r sum draft", "Résumé draft", local(12, 23, 17))]
    (tmp_path / "connections.json").write_text(json.dumps({"version": 1, "connections": {"gradescope": {
        "way": "paste", "values": {}, "since": moment(LOCAL), "found": "", "checked": moment(LOCAL), "error": "", "items": items,
        "lists": {"ENGL 110": {"when": moment(LOCAL), "count": 4, "of": ""}}}},
        "marks": {"done": {one["id"]: moment(LOCAL) for one in items[1:]}, "hidden": [], "kept": []}}), encoding="utf-8")
    text = ("Reading response\tNo Submission\tDec 15\tDec 22 at 11:59PM\nReading response\tNo Submission\tDec 22\tDec 29 at 11:59PM\n"
            "Reading quiz - Dec 21\tNo Submission\tDec 15\tDec 21 at 9:00AM\nRésumé draft\tNo Submission\tDec 15\tDec 23 at 5:00PM")
    listed = made(tmp_path).paste("gradescope", "ENGL 110", text, keep=True)["listing"]["due"]["items"]
    assert {(one["title"], one["due"]): bool(one.get("ticked")) for one in listed} == {
        ("Reading response", due_of(local(12, 22, 23, 59))): False, ("Reading response", due_of(local(12, 29, 23, 59))): True,
        ("Reading quiz - Dec 21", due_of(local(12, 21, 9))): True, ("Résumé draft", due_of(local(12, 23, 17))): True}


def test_a_date_with_no_year_is_the_nearest_ones_at_every_paste_and_a_wrong_first_guess_is_never_kept(tmp_path):
    # A year-long course's project, pasted in September for the end of April: read first as last April's and not listed. Kept from
    # the list before (a fix of the second review, taken out by the third), that guess stayed, and the project was never listed,
    # five days before it was due included. Read again at each paste, it is listed once April next is the nearer April.
    clock = [local(9, 15, 10)]
    here = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=School(), now=lambda: clock[0])
    text = "Unit 1 problems\tNo Submission\tSep 8 at 9:00AM\tSep 22 at 11:59PM\nYear project\tNo Submission\tSep 8 at 9:00AM\tApr 30 at 11:59PM"
    first = here.paste("gradescope", "AP CHEM", text, keep=True)
    assert first["old"] == 1 and [one["title"] for one in first["listing"]["due"]["items"]] == ["Unit 1 problems"]  # the nearest April is gone by
    for month, day in ((11, 20), (3, 1), (4, 25)):
        clock[0] = local(month, day, 10, year=2026 if month > 6 else 2027)
        again = here.paste("gradescope", "AP CHEM", text, keep=True)
        listed = [(one["title"], one["due"]) for one in again["listing"]["due"]["items"]]
        assert ("Year project", due_of(local(4, 30, 23, 59, year=2027))) in listed, (month, day)


def test_a_tick_an_earlier_build_kept_under_one_id_of_a_row_both_list_shows_before_anything_is_read_again(tmp_path):
    # The build of 20 December kept a tick under the id that was ticked alone. Opened with such a file, the row is ticked at once,
    # by either id, not only after the next read puts the tick under both.
    feed, clock = [feed_of(("1", "Quiz 6", "20261222", "BIO 201"))], [LOCAL]
    here = moving(tmp_path, feed, clock)
    here.paste("gradescope", "BIO 201", "Quiz 6\tNo Submission\tDec 15\tDec 22 at 11:59PM", "canvas", keep=True)
    row = next(one for one in here.listing()["due"]["items"] if one["title"] == "Quiz 6")
    assert row["merged"] and not row.get("ticked")
    saved = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    for ident in (row["merged"][0], row["id"]):
        saved["marks"] = {"done": {ident: moment(LOCAL)}, "hidden": [], "kept": []}
        (tmp_path / "connections.json").write_text(json.dumps(saved), encoding="utf-8")
        again = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=lambda url, headers=None, params=None: Reply(text=feed[0]), now=lambda: clock[0])
        assert next(one for one in again.listing()["due"]["items"] if one["title"] == "Quiz 6").get("ticked") is True, ident



def test_a_tick_on_an_assignment_named_in_another_script_never_goes_to_another(tmp_path):
    # Kept to English letters, every Korean name was "untitled": pasted again with another assignment alone, that one was ticked.
    here = made(tmp_path)
    first = here.paste("gradescope", "생물 201", "보고서\tNo Submission\tDec 15\tDec 22 at 5:00PM", keep=True)["listing"]["due"]["items"][0]
    here.mark(first["id"], True)
    again = here.paste("gradescope", "생물 201", "발표\tNo Submission\tDec 15\tDec 29 at 5:00PM", keep=True)["listing"]["due"]["items"]
    assert [(one["title"], bool(one.get("ticked"))) for one in again] == [("발표", False)]  # a report, then a presentation: no digits to tell them by


def test_a_tick_on_a_pasted_thing_stays_once_the_calendar_lists_it_and_the_list_no_longer_does(tmp_path):
    # Read again, a thing the calendar now lists beside a ticked pasted one takes the tick under its own id too, so the tick
    # stays when the next paste leaves it out (an instructor moved it from Gradescope to Canvas).
    feed, clock = [feed_of(("1", "Lab 2", "20261223", "BIO 201"))], [LOCAL]
    here = moving(tmp_path, feed, clock)
    quiz = next(one for one in here.paste("gradescope", "BIO 201", "Quiz 7\tNo Submission\tDec 15\tDec 22 at 11:59PM", keep=True)["listing"]["due"]["items"] if one["title"] == "Quiz 7")
    here.mark(quiz["id"], True)
    feed[0] = feed_of(("1", "Lab 2", "20261223", "BIO 201"), ("2", "Quiz 7", "20261222", "BIO 201"))
    here.check()
    after = here.paste("gradescope", "BIO 201", "Lab 2\tNo Submission\tDec 15\tDec 23 at 11:59PM", keep=True)["listing"]["due"]["items"]
    assert [(one["title"], one["source"], bool(one.get("ticked"))) for one in after if one["title"] == "Quiz 7"] == [("Quiz 7", "canvas", True)]


@pytest.mark.parametrize("then, follows", [("Lab 2", False), ("Quiz 10", False), ("Quiz 1 - Dec 22", True)])
def test_pasted_again_a_tick_follows_only_a_thing_of_a_related_name(tmp_path, then, follows):
    # Quiz 1 gone from the list, and another thing due at the very same time: another name is another thing, and not ticked;
    # Quiz 1 written with its day in its name is Quiz 1.
    here = made(tmp_path)
    quiz = here.paste("gradescope", "BIO 201", "Quiz 1\tNo Submission\tDec 15\tDec 22 at 5:00PM", keep=True)["listing"]["due"]["items"][0]
    here.mark(quiz["id"], True)
    after = here.paste("gradescope", "BIO 201", f"{then}\tNo Submission\tDec 15\tDec 22 at 5:00PM", keep=True)["listing"]["due"]["items"]
    assert [(one["title"], bool(one.get("ticked"))) for one in after] == [(then, follows)]


@pytest.mark.parametrize("then", ["moved", "dropped"])
def test_a_tick_an_earlier_build_kept_under_the_other_places_id_stays_when_that_place_moves_or_drops_the_thing(tmp_path, then):
    # The build of 20 December kept the tick under the calendar's id alone. At the first read in which the calendar moved or
    # dropped the quiz, that tick was forgotten before it reached the pasted quiz, which came back not done (the third review).
    feed, clock = [feed_of(("1", "Quiz 6", "20261222", "BIO 201"))], [LOCAL]
    here = moving(tmp_path, feed, clock)
    here.paste("gradescope", "BIO 201", "Quiz 6\tNo Submission\tDec 15\tDec 22 at 11:59PM", "canvas", keep=True)
    row = next(one for one in here.listing()["due"]["items"] if one["title"] == "Quiz 6")
    saved = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    saved["marks"] = {"done": {row["id"]: moment(LOCAL)}, "hidden": [], "kept": []}
    (tmp_path / "connections.json").write_text(json.dumps(saved), encoding="utf-8")
    keys = here._keys  # the same password store, so the calendar link is still there when it is opened again
    again = Connections(path=tmp_path / "connections.json", keys=keys, get=lambda url, headers=None, params=None: Reply(text=feed[0]), now=lambda: clock[0])
    feed[0] = feed_of(("1", "Quiz 6", "20261223", "BIO 201")) if then == "moved" else feed_of()
    again.check()
    pasted = [one for one in again.listing()["due"]["items"] if one["title"] == "Quiz 6" and one["source"] == "gradescope"]
    assert pasted and all(one.get("ticked") for one in pasted)


@pytest.mark.parametrize("address", [["canvas.school.test"], {"a": 1}, 5, True])
def test_a_setting_kept_as_anything_but_words_never_stops_the_window(tmp_path, address):
    (tmp_path / "connections.json").write_text(json.dumps({"version": 1, "connections": {"canvas": {"way": "token", "values": {"address": address}, "items": []}}}), encoding="utf-8")
    here = made(tmp_path)
    assert here.listing()["connections"][0]["key"] == "canvas" and here.mark("x", False)["ok"] is True
    assert here.paste("gradescope", "BIO 201", "Quiz 8\tDec 30 at 5:00PM", keep=True)["ok"] is True


def test_a_kept_thing_with_no_day_is_passed_over_and_never_stops_the_window(tmp_path):
    # Let through with no "day", a thing the calendar also listed stopped every listing once the two were each other's twins.
    feed, clock = [feed_of(("1", "Essay", "20261223", "BIO 201"))], [LOCAL]
    here = moving(tmp_path, feed, clock)
    here.paste("gradescope", "BIO 201", "Essay\tNo Submission\tDec 15\tDec 22 at 11:59PM\nQuiz 7\tNo Submission\tDec 15\tDec 29 at 5:00PM", "canvas", keep=True)
    saved = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    for one in saved["connections"]["gradescope"]["items"]:
        if one["title"] == "Essay":
            del one["day"]
    (tmp_path / "connections.json").write_text(json.dumps(saved), encoding="utf-8")
    again = Connections(path=tmp_path / "connections.json", keys=here._keys, get=lambda url, headers=None, params=None: Reply(text=feed[0]), now=lambda: clock[0])
    titles = [(one["title"], one["source"]) for one in again.listing()["due"]["items"] if one.get("kind") != "event"]
    assert ("Quiz 7", "gradescope") in titles and ("Essay", "gradescope") not in titles and ("Essay", "canvas") in titles
    assert again.check() is not None and again.mark("x", False)["ok"] is True


def test_pasted_again_under_another_places_spelling_a_things_tick_follows_it_even_when_its_date_moved(tmp_path):
    # Paste again opens on the calendar's "BIO201" for a list typed "BIO 201": with the course's spaces in its ids, every id
    # changed, and the tick on an essay given one more day was dropped (the third review).
    here = made(tmp_path)
    essay = here.paste("gradescope", "BIO 201", "Essay\tNo Submission\tDec 15\tDec 22 at 11:59PM", keep=True)["listing"]["due"]["items"][0]
    here.mark(essay["id"], True)
    again = here.paste("gradescope", "BIO201", "Essay\tNo Submission\tDec 15\tDec 23 at 11:59PM", keep=True)["listing"]["due"]["items"]
    assert [(one["title"], one["id"], bool(one.get("ticked"))) for one in again] == [("Essay", essay["id"], True)]
    assert gradescope.course_part("BIO 201") == gradescope.course_part("bio201") != gradescope.course_part("BIO 201+")



def test_a_tick_on_a_row_both_places_list_is_kept_under_each_ones_id_at_once(tmp_path):
    feed, clock = [feed_of(("1", "Quiz 6", "20261222", "BIO 201"))], [LOCAL]
    here = moving(tmp_path, feed, clock)
    here.paste("gradescope", "BIO 201", "Quiz 6\tNo Submission\tDec 15\tDec 22 at 11:59PM", "canvas", keep=True)
    row = next(one for one in here.listing()["due"]["items"] if one["title"] == "Quiz 6")
    here.mark(row["id"], True)
    kept = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))["marks"]["done"]
    assert set(kept) == {row["id"], *row["merged"]}  # what is on disk says it of both, whichever build reads it next


def test_an_earlier_builds_tick_on_the_pasted_half_of_a_row_stays_when_the_next_paste_leaves_it_out(tmp_path):
    # Ticked while only the list had it, then listed by the calendar too: the build of 20 December kept the tick on the pasted id
    # alone. Opened, and the list pasted again without it (moved to Canvas), the calendar's row is still Done.
    feed, clock = [feed_of(("1", "Quiz 6", "20261222", "BIO 201"))], [LOCAL]
    here = moving(tmp_path, feed, clock)
    here.paste("gradescope", "BIO 201", "Quiz 6\tNo Submission\tDec 15\tDec 22 at 11:59PM\nLab 2\tNo Submission\tDec 15\tDec 23 at 11:59PM", "canvas", keep=True)
    row = next(one for one in here.listing()["due"]["items"] if one["title"] == "Quiz 6")
    saved = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    saved["marks"] = {"done": {row["merged"][0]: moment(LOCAL)}, "hidden": [], "kept": []}
    (tmp_path / "connections.json").write_text(json.dumps(saved), encoding="utf-8")
    again = Connections(path=tmp_path / "connections.json", keys=here._keys, get=lambda url, headers=None, params=None: Reply(text=feed[0]), now=lambda: clock[0])
    after = again.paste("gradescope", "BIO 201", "Lab 2\tNo Submission\tDec 15\tDec 23 at 11:59PM", "canvas", keep=True)["listing"]["due"]["items"]
    assert [(one["source"], bool(one.get("ticked"))) for one in after if one["title"] == "Quiz 6"] == [("canvas", True)]
