"""What Noir says when nobody is looking at its window, and staying by the clock (24 December 2026). The user, offered drafts
that start by themselves, chose "Always ask me first": so what is posted is said, once, and nothing is drafted.

What is new is decided on listings made up here and on one the real Connections made. Everything of Windows' (the icon, its
notices, what starts with Windows, the window) is played by a stand-in for `Desk`; no test touches the desktop."""

import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

import pytest

from concierge import connections, notices
from concierge.browser import Helper, MemoryRegistry
from concierge.connections import Connections
from concierge.connections.shape import DONE, EXCUSED, HANDED_IN, MISSING, NOT_HANDED_IN
from concierge.ui import workspace
from concierge.ui.workspace import Bridge, background
from concierge.ui.workspace.background import APP_KEY, NAME, RUN_KEY, Background
from concierge.ui.workspace.saved import SavedWorkspace
from tests.test_course_reader import handed_over

APP = "NoirAgents.Noir.Workspace"
HERE = datetime.now().astimezone().replace(hour=15, minute=0, second=0, microsecond=0)  # three in the afternoon, on this computer's clock


def said(at: datetime) -> str:
    return at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def thing(title="Problem set 9", sort="hand_in", **more) -> dict:
    return {"id": f"canvas:{title}", "title": title, "course": "MATH 240", "sort": sort, "state": NOT_HANDED_IN, "due": said(HERE + timedelta(days=5, hours=2)), "day": False, "first": said(HERE), **more}


def grade(title="Midterm 1", **more) -> dict:
    return thing(title, "exam", **{"state": HANDED_IN, "graded": True, "posted": said(HERE), "first": "", "score": "41.5 / 50", **more})


def listed(*items, undated=(), places=()) -> dict:
    return {"due": {"items": list(items), "undated": list(undated)}, "connections": list(places)}


def place(name="Canvas", connected=True, **state) -> dict:
    return {"key": name.lower(), "name": name, "state": {"connected": connected, "out": False, "stopped": False, **state}}


def titles(listing, now=HERE):
    return [(one["kind"], one["title"]) for one in notices.news(listing, now)]


# ---------------------------------------------------------------- what is worth a word


def test_work_and_exams_listed_for_the_first_time_and_grades_posted_are_news_soonest_due_first():
    listing = listed(grade(), thing("Later", due=said(HERE + timedelta(days=9))), thing("Quiz 6", "exam"), thing("Sooner", due=said(HERE + timedelta(days=1))), undated=[grade("Final", due="")])
    assert titles(listing) == [("work", "Sooner"), ("exam", "Quiz 6"), ("work", "Later"), ("grade", "Final"), ("grade", "Midterm 1")]


def test_what_is_settled_hidden_ticked_or_no_work_of_the_users_is_no_news():
    for more in ({"state": HANDED_IN}, {"state": EXCUSED}, {"state": DONE}, {"ticked": True}, {"hidden": True}, {"graded": True}, {"sort": "other"}, {"sort": "event"}, {"first": ""}):
        assert titles(listed(thing(**{"sort": "hand_in", **more}))) == [], more
    assert titles(listed(thing(state=MISSING))) == [("work", "Problem set 9")]  # posted late and overdue already: still theirs to do
    assert titles(listed(grade(posted=""))) == [] and titles(listed(grade(hidden=True))) == []
    assert titles(listed(grade(graded=False))) == []  # a grade its place has taken back


def test_news_goes_back_to_the_start_of_yesterday_on_this_computers_clock():
    start = HERE.replace(hour=0) - timedelta(days=1)
    for at, new in ((start, True), (start - timedelta(seconds=1), False)):
        assert bool(titles(listed(thing(first=said(at))))) is new and bool(titles(listed(grade(posted=said(at))))) is new


def test_a_listing_that_is_no_listing_has_no_news():
    for odd in (None, [], {}, {"due": None}, {"due": {"items": None, "undated": None}}, listed("no thing", thing(first="soon")), listed(grade(posted=7), undated=[None])):
        assert notices.news(odd, HERE) == []


def test_the_practice_schools_posted_grades_are_news_and_its_old_ones_are_not():
    listing = Connections(practice=True).connect("canvas", "own", {"address": "canvas.school.test", "agreed": True})["listing"]
    now = datetime.now(timezone.utc)
    stamped = sorted(one["title"] for one in listing["due"]["items"] if one.get("posted"))
    assert stamped and [title for _, title in titles(listing, now)] == stamped
    assert titles(listing, now + timedelta(days=3)) == []


# ---------------------------------------------------------------- how it is said


def test_one_thing_is_said_with_its_course_and_day_and_leads_to_it():
    due = HERE.replace(hour=17) + timedelta(days=5)
    told = notices.words(notices.news(listed(thing(due=said(due))), HERE), HERE)
    assert told == {"title": "Problem set 9 was posted", "text": f"MATH 240, due {due:%a} {due.day} {due:%b} at 17:00. Open Noir to read it and start on it.", "open": "canvas:Problem set 9"}
    assert titles(listed(thing("Lecture 12/27", "quiz"))) == [("exam", "Lecture 12/27")]  # a quiz that was posted is told as one is: it is on a day, and easily forgotten
    exam = notices.words(notices.news(listed(thing("Quiz 6", "exam", due=said(HERE + timedelta(hours=2)))), HERE), HERE)
    assert exam["title"] == "Quiz 6 was posted" and exam["text"] == "MATH 240, due today at 17:00. Open Noir to see it."  # nothing of a draft: none is ever offered for an exam
    assert notices.when(said(HERE + timedelta(days=1)), True, HERE) == "due tomorrow" and notices.when("", False, HERE) == ""
    bare = notices.words(notices.news(listed(thing(course="", due="")), HERE), HERE)
    assert bare["text"] == "Open Noir to read it and start on it."


def test_a_grade_is_said_to_be_posted_and_never_what_it_was():
    told = notices.words(notices.news(listed(grade()), HERE), HERE)
    assert told == {"title": "Grade posted: Midterm 1", "text": "MATH 240. Open Noir to see it.", "open": "canvas:Midterm 1"}
    many = notices.words(notices.news(listed(grade(), grade("Midterm 2"), thing()), HERE), HERE)
    assert "41.5" not in json.dumps([told, many])


def test_several_at_once_are_one_notice_that_leads_home():
    two = notices.words(notices.news(listed(thing(), thing("Lab report 4", course="BIO 201")), HERE), HERE)
    assert two == {"title": "2 new things were posted", "text": "Lab report 4 (BIO 201) and Problem set 9 (MATH 240).", "open": ""}
    grades = notices.words(notices.news(listed(grade(), grade("Midterm 2")), HERE), HERE)
    assert grades["title"] == "2 grades were posted"
    mixed = notices.words(notices.news(listed(thing(), grade(), grade("Quiz 1"), grade("Quiz 2")), HERE), HERE)
    assert mixed["title"] == "1 new and 3 grades posted" and mixed["text"] == "Problem set 9 (MATH 240), Midterm 1 (MATH 240), Quiz 1 (MATH 240) and 1 more."
    assert notices.words([], HERE) is None


def test_a_long_name_is_cut_and_never_the_word_of_what_happened():
    long = "Problem set 9: everything about equalising storage, fire flow and the reserve in small towns"
    for item, starts, ends in ((thing(long), "Problem set 9: ", "… was posted"), (grade(long), "Grade posted: Problem set 9: ", "…")):
        told = notices.words(notices.news(listed(item), HERE), HERE)
        assert len(told["title"]) <= notices.MAX_TITLE and told["title"].startswith(starts) and told["title"].endswith(ends)
    many = notices.words(notices.news(listed(*(thing(f"{n} {long}", course=long) for n in range(5))), HERE), HERE)
    assert len(many["text"]) <= notices.MAX_TEXT


def test_a_drafts_end_is_said_as_it_was_and_never_as_done():
    finished = notices.of_draft("Problem set 9", "Finished", "canvas:9")
    assert finished == {"title": "A draft is waiting for you", "text": "Open Noir to check it. Nothing was handed in.", "open": "canvas:9"}
    assert notices.of_draft("Problem set 9", "Incomplete", "x")["title"] == "A draft stopped early"
    assert notices.of_draft("Problem set 9", "Failed", "x")["title"] == "A draft didn't work"  # and none names what it is of: a notice may be on a shared screen


def test_a_sign_in_that_ran_out_or_a_place_that_stopped_is_said_since_silence_would_read_as_nothing_new():
    told = notices.Notices()
    out = notices.words(told.fresh(listed(places=[place(out=True)]), HERE), HERE)
    assert out == {"title": "Canvas needs your sign-in", "text": "Noir can't read it until you sign in again. Open Noir to do it.", "open": ""}
    assert told.fresh(listed(places=[place(out=True)]), HERE) == []  # once, however often it is asked meanwhile
    assert told.fresh(listed(places=[place()]), HERE) == []  # signed in again
    assert told.fresh(listed(places=[place(out=True)]), HERE)  # and out once more, later: that is new
    stopped = notices.words(notices.Notices().fresh(listed(places=[place("Gradescope", stopped=True)]), HERE), HERE)
    assert stopped == {"title": "Noir stopped reading Gradescope", "text": "Open Noir to see why.", "open": ""}
    assert notices.Notices().fresh(listed(places=[place(connected=False, out=True), None, {"state": None}]), HERE) == []


def test_a_place_that_needs_the_user_is_never_lost_beside_other_news():
    both = notices.words(notices.Notices().fresh(listed(thing(), places=[place("Gradescope", out=True)]), HERE), HERE)
    assert both["title"] == "Problem set 9 was posted" and both["text"].endswith(" Gradescope needs you too.") and both["open"] == "canvas:Problem set 9"
    long = "Problem set 9: everything about equalising storage, fire flow and the reserve in small towns"
    many = notices.words(notices.Notices().fresh(listed(*(thing(f"{n} {long}", course=long) for n in range(5)), places=[place("Gradescope", out=True)]), HERE), HERE)
    assert many["text"].endswith("… Gradescope needs you too.") and len(many["text"]) <= notices.MAX_TEXT
    two = notices.words(notices.Notices().fresh(listed(places=[place(out=True), place("Panopto", out=True)]), HERE), HERE)
    assert two == {"title": "Noir needs you", "text": "It can't read Canvas and Panopto until you open Noir and see to it.", "open": ""}


# ---------------------------------------------------------------- each once


def test_each_thing_is_told_once_after_a_restart_too(tmp_path):
    path = tmp_path / notices.FILE_NAME
    first = notices.Notices(path)
    assert [one["title"] for one in first.fresh(listed(thing()), HERE)] == ["Problem set 9"] and first.fresh(listed(thing()), HERE) == []
    assert notices.Notices(path).fresh(listed(thing()), HERE) == []
    assert [one["title"] for one in notices.Notices(path).fresh(listed(thing(), thing("Lab report 4")), HERE)] == ["Lab report 4"]
    # Its grade is news of its own, though the thing was told of when it was posted.
    assert [one["kind"] for one in notices.Notices(path).fresh(listed(grade("Problem set 9")), HERE)] == ["grade"]


def test_a_row_that_becomes_another_places_is_the_same_thing(tmp_path):
    told = notices.Notices(tmp_path / notices.FILE_NAME)
    told.fresh(listed(thing(id="gradescope:9")), HERE)
    assert told.fresh(listed(thing("Problem Set #9", id="canvas:9", merged=["gradescope:9"], first=said(HERE + timedelta(minutes=5)))), HERE) == []  # put together with the course site's row, which has the name and the moment
    assert told.fresh(listed(thing(id="gradescope:9:renamed-course")), HERE) == []  # its id moved: the same title, first seen the same moment
    assert told.fresh(listed(thing(id="other:9", first=said(HERE - timedelta(hours=1)))), HERE)  # another thing of that name


def test_what_was_told_is_kept_short_and_a_file_of_nonsense_stops_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(notices, "MOST_TOLD", 4)
    path = tmp_path / notices.FILE_NAME
    for n in range(5):
        notices.Notices(path).fresh(listed(thing(f"Work {n}")), HERE)
    kept = json.loads(path.read_text("utf-8"))["told"]
    assert len(kept) == 4 and any("Work 4" in one for one in kept) and not any("Work 1" in one for one in kept)
    for odd in ("not json", "[]", '{"told": 5}', '{"told": [7, null]}'):
        path.write_text(odd, "utf-8")
        assert notices.Notices(path).fresh(listed(thing()), HERE)
    assert notices.Notices().fresh(listed(thing()), HERE)  # nowhere to keep it: remembered in memory


# ---------------------------------------------------------------- by the clock


class Desk:
    """Stands in for Windows: remembers what it was asked, and lets the test press."""

    here = True

    def __init__(self):
        self.icons, self.up, self.said, self.front, self.shown, self.keys, self.closing, self.refuses = 0, None, [], False, 0, {}, None, False

    def icon(self, open_, leave, pressed):
        if self.up is None:
            self.icons, self.up = self.icons + 1, {"open": open_, "leave": leave, "pressed": pressed}

    def no_icon(self):
        self.up = None

    def notify(self, title, text):
        self.said.append((title, text))

    def in_front(self, window):
        return self.front

    def show(self, window):
        self.shown += 1

    def hold(self, window, closing):
        self.closing = closing

    def read(self, key, name):
        return self.keys.get((key, name), "")

    def write(self, key, name, value):
        if self.refuses:
            raise OSError("not allowed")
        self.keys[(key, name)] = value

    def erase(self, key, name):
        self.keys.pop((key, name), None)


class Window:
    def __init__(self):
        self.hidden, self.gone = threading.Event(), threading.Event()

    def hide(self):
        self.hidden.set()

    def destroy(self):
        self.gone.set()


class Room:
    """A Background with its stand-ins, its window taken."""

    def __init__(self, tmp_path, worth=True, page=lambda script: True):
        self.desk, self.window, self.asked, self.folder = Desk(), Window(), [], tmp_path

        def told(script):
            self.asked.append(script)
            return page(script)

        python = tmp_path / "venv" / "python.exe"
        python.parent.mkdir(exist_ok=True)
        python.with_name("pythonw.exe").write_bytes(b"")
        self.at = Background(tmp_path / "data", self.desk, APP, page=told, worth=lambda: worth, root=tmp_path / "a repo", python=str(python), now=lambda: HERE)
        self.at.take(self.window)

    def close(self, by_user=True):
        return self.desk.closing(by_user)

    def wait(self, event):
        return event.wait(5)

    def until(self, holds):
        end = time.time() + 5
        while not holds() and time.time() < end:
            time.sleep(0.01)
        return holds()


def test_until_the_user_has_said_closing_asks_once_and_a_second_close_is_a_close(tmp_path):
    room = Room(tmp_path)
    assert room.at.told() == {"here": True, "why": "", "keep": None, "starts": False} and room.desk.up is None  # nothing by the clock unasked
    assert room.close() is True and room.until(lambda: room.asked == ["window.noir.app.closing()"])
    assert not room.window.gone.is_set() and not room.window.hidden.is_set()
    assert room.close() is False  # the user pressed X again: it closes, and nothing was chosen
    assert room.at.keep is None


def test_with_no_place_connected_closing_the_window_ends_noir_as_it_did(tmp_path):
    room = Room(tmp_path, worth=False)
    assert room.close() is False and room.asked == []


def test_a_page_that_cant_ask_never_holds_the_window_open(tmp_path):
    def broken(script):
        raise RuntimeError("the page is gone")

    for page in (broken, lambda script: None):
        room = Room(tmp_path, page=page)
        assert room.close() is True and room.wait(room.window.gone)
        assert room.close() is False


def test_windows_shutting_down_is_never_held_up(tmp_path):
    room = Room(tmp_path)
    assert room.close(by_user=False) is False and room.asked == []
    room.at.choose(keep=True)
    assert room.close(by_user=False) is False and not room.window.hidden.is_set()


def test_kept_the_window_hides_and_the_icon_brings_it_back_or_quits(tmp_path):
    room = Room(tmp_path)
    room.close()
    assert room.at.answer(True)["keep"] is True and room.wait(room.window.hidden)
    assert room.desk.icons == 1 and room.at.keep is True
    room.window.hidden.clear()
    assert room.close() is True and room.wait(room.window.hidden)  # and at every close from then on, unasked
    room.desk.up["open"]()
    assert room.desk.shown == 1
    leave = room.desk.up["leave"]
    leave()
    assert room.window.gone.is_set() and room.desk.up is None and room.close() is False  # quitting is not held back
    again = Room(tmp_path)  # the next start: kept, and the icon is there from the first
    assert again.at.keep is True and again.desk.icons == 1 and again.desk.up is not None


def test_a_no_ends_noir_and_it_isnt_asked_again(tmp_path):
    room = Room(tmp_path)
    room.close()
    assert room.at.answer(False)["keep"] is False and room.wait(room.window.gone)
    again = Room(tmp_path)
    assert again.close() is False and again.asked == [] and again.desk.up is None


def test_starting_with_windows_is_a_switch_of_its_own_and_goes_off_with_the_first(tmp_path):
    room = Room(tmp_path)
    assert room.at.choose(starts=True)["starts"] is False and room.desk.keys == {}  # it means nothing without staying by the clock
    room.at.choose(keep=True)
    assert room.at.told()["starts"] is False and room.desk.keys == {(rf"{APP_KEY}\{APP}", "DisplayName"): "Noir"}
    assert room.at.choose(starts=True)["starts"] is True
    starter = tmp_path / "data" / background.STARTER
    assert room.desk.keys[(RUN_KEY, NAME)] == f'"{tmp_path / "venv" / "pythonw.exe"}" "{starter}"'
    compile(starter.read_text("utf-8"), str(starter), "exec")
    assert repr(str(tmp_path / "a repo")) in starter.read_text("utf-8") and '["--quiet"]' in starter.read_text("utf-8")
    assert room.at.choose(starts=False)["starts"] is False and (RUN_KEY, NAME) not in room.desk.keys and not starter.exists()
    room.at.choose(starts=True)
    told = room.at.choose(keep=False)
    assert (told["keep"], told["starts"]) == (False, False) and room.desk.keys == {} and not starter.exists() and room.desk.up is None


def test_what_windows_refuses_is_said(tmp_path):
    room = Room(tmp_path)
    room.at.choose(keep=True)
    room.desk.refuses = True
    told = room.at.choose(starts=True)
    assert told["ok"] is False and told["why"] == background.NOT_KEPT and told["starts"] is False


def test_the_starter_file_starts_noir_with_no_window_from_where_it_is(tmp_path):
    # Run as Windows would, by its own path from another folder, on a made-up Noir that says how it was started.
    root = tmp_path / "a repo"
    made = root / "concierge" / "ui" / "workspace"
    made.mkdir(parents=True)
    (root / "concierge" / "__init__.py").write_text("", "utf-8")
    (root / "concierge" / "ui" / "__init__.py").write_text("", "utf-8")
    (made / "__init__.py").write_text("import os\ndef run(args):\n    print(args, os.getcwd())\n    return 0\n", "utf-8")
    room = Room(tmp_path)
    room.at.choose(keep=True)
    room.at.choose(starts=True)
    done = subprocess.run([sys.executable, str(tmp_path / "data" / background.STARTER)], capture_output=True, text=True, cwd=str(tmp_path), timeout=60)
    assert done.returncode == 0 and done.stdout.strip() == f"['--quiet'] {root}", done.stderr


def test_notices_are_said_by_the_clock_only_once_and_never_over_the_open_window(tmp_path):
    room = Room(tmp_path)
    room.at.heard(listed(thing()))
    assert room.desk.said == []  # not kept by the clock: the window says it
    room.at.choose(keep=True)
    room.at.heard(listed(thing()))
    assert room.desk.said == []  # told on Home already, before it was closed
    room.at.heard(listed(thing(), thing("Lab report 4", course="BIO 201")))
    assert [title for title, _ in room.desk.said] == ["Lab report 4 was posted"]
    room.desk.front = True
    room.at.heard(listed(thing("Essay")))
    room.at.ended("Essay", "Finished", "canvas:Essay")
    assert len(room.desk.said) == 1  # the window is in front: it is on Home
    room.desk.front = False
    room.at.ended("Essay", "Finished", "canvas:Essay")
    assert room.desk.said[-1][0] == "A draft is waiting for you"


def test_a_pressed_notice_opens_what_it_was_about(tmp_path):
    room = Room(tmp_path)
    room.at.choose(keep=True)
    room.at.heard(listed(thing()))
    room.desk.up["pressed"]()
    assert room.desk.shown == 1 and room.asked == ['window.noir.app.noticed("canvas:Problem set 9")']
    room.at.heard(listed(thing("One"), thing("Two")))
    room.desk.up["pressed"]()
    assert room.asked[-1] == 'window.noir.app.noticed("home")'
    room.at.open()
    assert room.asked[2:] == ["window.noir.app.render()"]  # opened from the icon: where it was, drawn anew, since "today" may have been yesterday


def test_a_page_not_there_yet_doesnt_stop_the_window_from_opening(tmp_path):
    def early(script):
        raise RuntimeError("still loading")

    room = Room(tmp_path, page=early)
    room.at.open("canvas:9")
    room.at.open()
    assert room.desk.shown == 2


def test_a_notice_that_cant_be_shown_stops_nothing(tmp_path):
    room = Room(tmp_path)
    room.at.choose(keep=True)

    def broken(title, text):
        raise OSError("no icon")

    room.desk.notify = broken
    room.at.heard(listed(thing()))  # nothing raised


def test_another_system_has_none_of_it(tmp_path):
    desk = Desk()
    desk.here = False
    at = Background(tmp_path / "data", desk, APP)
    at.take(Window())
    assert at.told() == {"here": False, "why": background.NOT_HERE, "keep": False, "starts": False} and desk.closing is None
    assert at.choose(keep=True)["ok"] is False and not (tmp_path / "data").exists()


# ---------------------------------------------------------------- the window's side of it


class Page:
    def __init__(self, draft=None):
        self.scripts, self.draft = [], draft

    def evaluate_js(self, script):
        self.scripts.append(script)
        return self.draft if ".drafted(" in script else None


class Told:
    def __init__(self):
        self.heard_, self.ended_ = [], []

    def heard(self, listing):
        self.heard_.append(listing)

    def ended(self, *more):
        self.ended_.append(more)


def bridge(draft=None):
    made = Bridge(SavedWorkspace(None))
    made._window, made._background = Page(draft), Told()
    return made


def test_a_draft_that_ends_is_told_of_by_what_the_page_says_it_was_of():
    made = bridge({"id": "canvas:9", "title": "Problem set 9"})
    for kind in ("Started", "Step", "Finished", "Stopped", "Incomplete", "Failed"):
        made._tell({"type": kind, "run": "r1"})
    assert made._background.ended_ == [("Problem set 9", kind, "canvas:9") for kind in ("Finished", "Incomplete", "Failed")]  # one the user stopped is no news
    assert made._window.scripts.count('window.noir.app.drafted("r1")') == 3
    other = bridge(None)  # any other run
    other._tell({"type": "Finished", "run": "r2"})
    assert other._background.ended_ == [] and any("store.heard" in one for one in other._window.scripts)


def test_every_reading_of_the_places_is_looked_at_for_news():
    made = bridge()
    made._told_places({"due": {}})
    made.check_connections()
    assert len(made._background.heard_) == 2


def test_noir_moved_to_another_folder_is_still_what_windows_starts(tmp_path):
    room = Room(tmp_path)
    assert room.at.choose(keep=True, starts=True)["starts"] is True
    moved = tmp_path / "data" / background.STARTER
    moved.write_text(moved.read_text(encoding="utf-8").replace("os.chdir(", "os.chdir('C:/elsewhere') or ("), encoding="utf-8")
    assert room.at.told()["starts"] is False  # it names a folder Noir isn't in: nothing would start
    room.at.take(Window())
    assert room.at.told()["starts"] is True


def test_two_readings_that_end_together_say_a_thing_once():
    told, both = notices.Notices(), threading.Barrier(2)
    found = []

    def read():
        both.wait()
        found.append(len(told.fresh(listed(thing("Lab 1")), HERE)))

    for _ in range(20):
        told._told, found[:] = [], []
        going = [threading.Thread(target=read) for _ in range(2)]
        [one.start() for one in going]
        [one.join() for one in going]
        assert sorted(found) == [0, 1]


def test_a_practice_run_has_nothing_by_the_clock():
    made = Bridge(SavedWorkspace(None))
    assert made.background() == {"here": False, "why": "", "keep": False, "starts": False}
    assert made.set_background(True)["ok"] is False and made.close_answer(True)["ok"] is False


def test_started_with_windows_after_it_was_switched_off_noir_ends_at_once(monkeypatch):
    monkeypatch.setattr(workspace, "first_workspace", lambda folder: True)
    monkeypatch.setattr(background.Desk, "here", True)
    opened = []

    class Web:
        def __getattr__(self, name):
            if name.startswith("__"):
                raise AttributeError(name)  # Python's own questions as it imports it
            opened.append(name)
            raise AssertionError("nothing may be opened")

    monkeypatch.setitem(sys.modules, "webview", Web())
    assert workspace.main(["--quiet"]) == 0 and opened == []


@pytest.mark.skipif(sys.platform != "win32", reason="the doorbell is Windows' own named event")
def test_the_copy_that_runs_hears_a_second_start():
    name = f"NoirAgents.Test.{os.getpid()}"
    heard = threading.Semaphore(0)
    assert background.Doorbell(name).ring() is False  # nobody is there
    bell = background.Doorbell(name)
    bell.listen(heard.release)
    for _ in range(2):
        assert background.Doorbell(name).ring() is True and heard.acquire(timeout=5)


@pytest.mark.skipif(sys.platform != "win32", reason="both are Windows' own named things")
def test_the_copy_that_holds_the_folder_is_the_one_that_hears(tmp_path):
    # Windows keeps one name for one thing: named as the guard is, the bell was never made and a second start brought nothing back (found by the real-window play).
    assert workspace.first_workspace(tmp_path) is True
    heard = threading.Event()
    background.Doorbell(workspace._named(tmp_path)).listen(heard.set)
    assert background.Doorbell(workspace._named(tmp_path)).ring() is True and heard.wait(5)


def test_a_reading_that_lands_as_noir_opens_is_noticed_too(tmp_path, monkeypatch):
    # The first look at what the browser's side wrote was taken some seconds after opening, so what landed before it was
    # taken for how things stood, and new work in it was told of only hours later (found by the real-window play).
    monkeypatch.setattr(connections, "HELPER_LOOK_SECONDS", 0.6)
    handed_over(tmp_path / "school")
    here = Connections(path=tmp_path / "connections.json", keys=connections.MemoryKeys(), helper=Helper(tmp_path / "school", registry=MemoryRegistry(), here=True, python="python"))
    assert here.connect("canvas", "browser", {"agreed": True})["ok"]
    heard = threading.Event()
    here.watch(lambda listing: heard.set())
    try:
        time.sleep(0.2)
        file = next((tmp_path / "school").glob("sites/*/read.json"))
        os.utime(file, ns=(1, 1))  # written again
        assert heard.wait(5)
    finally:
        here.stop()
