"""The workspace window: its page has what it asks for, what the user makes is kept safely,
nothing in it pretends to work, and the cast's drawings are the ones the script draws."""

import inspect
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

from concierge.ui import window, workspace
from concierge.ui.workspace import NO_RUNTIME, Bridge, cast
from concierge.ui.workspace import saved as saved_module
from concierge.ui.workspace.saved import MAX_BYTES, SavedWorkspace

SCRIPTS = sorted(workspace.PAGES.glob("*.js"))


def test_the_page_has_every_file_it_asks_for_and_none_from_the_internet(capsys):
    assert workspace.missing() == []
    assert workspace.main(["--check"]) == 0
    assert "every file it asks for" in capsys.readouterr().out
    sheet = (workspace.PAGES / "noir.css").read_text(encoding="utf-8")
    assert "http" not in sheet  # no font or picture fetched: it must work with no internet


def test_a_file_that_is_missing_is_named_and_the_window_does_not_open(tmp_path, monkeypatch, capsys):
    (tmp_path / "index.html").write_text('<link href="look.css"><script src="there.js"></script><script src="https://example.com/x.js"></script>', encoding="utf-8")
    (tmp_path / "there.js").write_text("", encoding="utf-8")
    monkeypatch.setattr(workspace, "PAGES", tmp_path)
    assert workspace.missing() == ["https://example.com/x.js", "look.css"]
    assert workspace.main(["--check"]) == 1
    assert "Missing: https://example.com/x.js, look.css" in capsys.readouterr().out


def test_it_opens_big_in_the_middle_and_never_smaller_than_it_can_be():
    assert workspace.open_size((0, 0, 1920, 1032)) == (96, 51, 1728, 929)
    x, y, wide, tall = workspace.open_size((0, 0, 700, 600))
    assert (wide, tall) == workspace.SMALLEST and x >= 0 and y >= 0


def test_its_window_can_be_open_beside_the_app_without_being_taken_for_it():
    # Starting the app a second time brings forward the window called exactly "Noir".
    assert workspace.WORKSPACE_TITLE != window.TITLE
    assert workspace.WORKSPACE_APP_ID != window.APP_ID


def test_what_is_made_is_kept_and_read_back(tmp_path):
    saved = SavedWorkspace(tmp_path / "NoirAgents" / "workspace.json")
    assert saved.kept and saved.read() == ""
    assert saved.write('{"version": 1, "spaces": []}')
    assert SavedWorkspace(saved.path).read() == '{"version": 1, "spaces": []}'
    assert [item.name for item in saved.path.parent.iterdir()] == ["workspace.json"]  # the draft was swapped in, not left


def test_a_file_that_can_no_longer_be_read_is_set_aside_not_written_over(tmp_path):
    path = tmp_path / "workspace.json"
    path.write_text("{ half a file", encoding="utf-8")
    saved = SavedWorkspace(path)
    assert saved.read() == ""
    assert (tmp_path / "workspace.json.unreadable").read_text(encoding="utf-8") == "{ half a file"
    assert saved.write('{"version": 1}') and saved.read() == '{"version": 1}'


# What the review of 26 December 2026 found of how the workspace is kept.


def test_one_another_program_holds_is_waited_for_and_never_taken_for_none(tmp_path, monkeypatch):
    path = tmp_path / "workspace.json"
    path.write_text('{"version": 1, "spaces": [1]}', encoding="utf-8")
    monkeypatch.setattr(saved_module, "READ_WAIT", 0)
    real, held = Path.read_bytes, {"left": 3}

    def shut(self):
        if self.name == "workspace.json" and held["left"]:
            held["left"] -= 1
            raise PermissionError("another program has it")
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", shut)
    assert SavedWorkspace(path).read() == '{"version": 1, "spaces": [1]}'  # let go of in a moment
    held["left"] = 10_000
    saved = SavedWorkspace(path)
    assert Bridge(saved).load() == {"text": "", "kept": False, "after": 1000, "why": saved_module.HELD_SHUT}
    assert saved.write('{"version": 1, "spaces": []}') is False
    held["left"] = 0
    assert path.read_text(encoding="utf-8") == '{"version": 1, "spaces": [1]}' and [one.name for one in tmp_path.iterdir()] == ["workspace.json"]
    assert saved.read() and saved.kept and saved.write('{"version": 1}')  # read after all: kept again


def test_a_file_in_another_writing_is_set_aside_and_one_with_an_editors_mark_is_read(tmp_path):
    path = tmp_path / "workspace.json"
    for raw in ('{"version": 1, "name": "한국어"}'.encode("utf-16"), '{"version": 1, "name": "한국어"}'.encode("cp949")):
        path.write_bytes(raw)
        assert SavedWorkspace(path).read() == "" and not path.exists() and (tmp_path / "workspace.json.unreadable").read_bytes() == raw
    path.write_bytes(b"\xef\xbb\xbf" + b'{"version": 1}')
    assert SavedWorkspace(path).read() == '{"version": 1}'


def test_one_another_version_wrote_is_copied_before_it_is_written_over(tmp_path):
    path = tmp_path / "workspace.json"
    path.write_text('{"version": 7, "spaces": [1]}', encoding="utf-8")
    saved = SavedWorkspace(path)
    assert saved.read()
    assert saved.write('{"version": 1}') and saved.write('{"version": 1, "spaces": []}')
    assert (tmp_path / "workspace.json.version-7").read_text(encoding="utf-8") == '{"version": 7, "spaces": [1]}' and len(list(tmp_path.iterdir())) == 2
    # Used again since, that version's work is copied again; the same work is copied once.
    for n in (2, 2, 3):
        path.write_text(f'{{"version": 7, "spaces": [{n}]}}', encoding="utf-8")
        assert saved.read() and saved.write('{"version": 1}')
    assert sorted(one.read_text(encoding="utf-8")[-4:-1] for one in tmp_path.glob("*.version-7*")) == ["[1]", "[2]", "[3]"]


def test_a_save_that_comes_late_is_never_put_over_a_newer_one(tmp_path):
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"))
    assert bridge.save('{"version": 1, "n": 2}', 2) and bridge.save('{"version": 1, "n": 1}', 1)
    assert bridge.load()["text"] == '{"version": 1, "n": 2}'
    # The page opened anew counts on from there, past what the one before may still have under way: that one's comes late, and is let go.
    begins = bridge.load()["after"] + 1
    assert bridge.save('{"version": 1, "n": 3}', begins) and bridge.save('{"version": 1, "n": "old"}', 58) and bridge.load()["text"] == '{"version": 1, "n": 3}'


def test_a_term_of_drafts_is_not_too_much_to_keep(tmp_path):
    assert SavedWorkspace(tmp_path / "workspace.json").write('{"big": "' + "x" * 8_000_000 + '"}') is True


def test_a_call_still_under_way_does_not_hold_the_program_open(tmp_path):
    """The real end of the real program, in one of its own: a window that closes while a page's call has a minute to go."""
    script = tmp_path / "play.py"
    script.write_text("import threading, time\nfrom concierge.ui import workspace\nworkspace.END_SECONDS = 0.5\n"
                      "workspace.main = lambda argv=None: threading.Thread(target=time.sleep, args=(60,)).start() or 0\nraise SystemExit(workspace.run([]))\n", encoding="utf-8")
    began = time.monotonic()
    done = subprocess.run([sys.executable, str(script)], cwd=Path(__file__).parent.parent, env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent)}, timeout=50, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert time.monotonic() - began < 30


@pytest.mark.skipif(sys.platform != "win32", reason="Windows starts it with no console")
def test_started_with_windows_and_no_console_it_ends_all_the_same(tmp_path):
    """The real program again, as "Start with Windows" starts it: with nowhere to print to, and asked to flush that, it never ended."""
    ended = tmp_path / "ended.txt"
    script = tmp_path / "play.py"
    script.write_text(f"import os, sys, threading, time\nsys.stdout = sys.stderr = None\nfrom concierge.ui import workspace\nworkspace.END_SECONDS = 0.5\n"
                      f"real = os._exit\nos._exit = lambda code: (open(r'{ended}', 'w').write(str(code)), real(code))\n"
                      "workspace.main = lambda argv=None: threading.Thread(target=time.sleep, args=(60,)).start() or 0\nraise SystemExit(workspace.run([]))\n", encoding="utf-8")
    subprocess.run([sys.executable, str(script)], cwd=Path(__file__).parent.parent, env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent)}, timeout=30, check=False)
    assert ended.read_text() == "0"


def test_a_plans_app_that_is_still_answering_is_ended_with_the_program():
    said = inspect.getsource(workspace.main)
    assert said.index("webview.start(") < said.index("run.stopped.set()") < said.index("end_started()")


def test_only_a_workspace_is_ever_written(tmp_path):
    saved = SavedWorkspace(tmp_path / "workspace.json")
    for not_one in ("", "not a workspace", "[1, 2]", '"text"', '{"big": "' + "x" * MAX_BYTES + '"}', None, 7):
        assert saved.write(not_one) is False
    assert not saved.path.exists()


def test_a_practice_run_keeps_nothing_on_the_disk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    saved = SavedWorkspace(None)
    assert not saved.kept and saved.write('{"version": 1}') and saved.read() == '{"version": 1}'
    assert list(tmp_path.iterdir()) == []
    assert Bridge(saved).load() == {"text": '{"version": 1}', "kept": False, "after": 1000}


def test_the_page_asks_this_side_only_for_what_it_has(tmp_path):
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"))
    has = {name for name in dir(bridge) if not name.startswith("_")}
    assert has == {"load", "save", "pick", "pick_files", "describe", "fit", "samples", "open_link", "open_file", "runtime", "start", "answer", "stop",
                   "connections", "connect", "disconnect", "check_connections", "sign_in_place", "stop_connecting", "material", "fetch_material", "hand_in", "mark_done", "ignore_thing", "hide_course", "choose_series", "paste_list", "remove_list", "match_course", "sort_thing", "place_groups", "follow_course", "unfollow_course", "gather_course", "writing", "ai_rules", "find_lectures", "course_lectures", "lecture_material",
                   "thing_asks", "split_thing", "course_whole", "read_place_now", "fetch_file_again", "show_helper", "thing_pictures", "thing_material", "agree_place", "set_shares", "place_score", "part_thing", "course_pictures", "course_sites",
                   "background", "set_background", "close_answer",
                   "models", "use_plan", "sign_in_plan", "get_plan",
                   "skills", "keep_where", "keep_result", "save_skill", "delete_skill", "add_skill"}
    asked = set()
    for script in SCRIPTS:
        asked |= set(re.findall(r"\bapi(?:\(\))?\.(\w+)\(", script.read_text(encoding="utf-8")))
    assert asked and asked <= has
    assert bridge.save('{"version": 1}') is True and bridge.load() == {"text": '{"version": 1}', "kept": True, "after": 1000}
    assert bridge.pick() == ""  # no window yet: nothing to choose from


def test_a_practice_run_has_no_runtime_and_says_so():
    bridge = Bridge(SavedWorkspace(None))
    assert bridge.runtime() == {"connected": False, "why": NO_RUNTIME, "model": ""}
    assert bridge.start({"run": "r1"}) == {"ok": False, "why": NO_RUNTIME}
    assert bridge.answer("r1", True) is None and bridge.stop("r1") is None


def test_a_task_is_handed_to_the_engine_and_what_it_says_is_passed_to_the_page_as_it_is():
    class Engine:
        def __init__(self):
            self.calls = []

        def state(self):
            return {"connected": True, "why": "", "model": "the built-in model"}

        def start(self, brief):
            self.calls.append(("start", brief))
            return {"ok": True, "way": "text"}

        def answer(self, run, yes):
            self.calls.append(("answer", run, yes))

        def stop(self, run):
            self.calls.append(("stop", run))

    class Page:
        def __init__(self):
            self.ran = []

        def evaluate_js(self, script):
            self.ran.append(script)

    engine, page = Engine(), Page()
    bridge = Bridge(SavedWorkspace(None), engine)
    bridge._tell({"type": "Step", "run": "r1", "text": "too early"})  # no window yet: dropped, not an error
    bridge._window = page
    assert bridge.runtime()["connected"] is True
    assert bridge.start({"run": "r1"}) == {"ok": True, "way": "text"}
    bridge.answer("r1", True)
    bridge.stop("r1")
    assert engine.calls == [("start", {"run": "r1"}), ("answer", "r1", True), ("stop", "r1")]
    bridge._tell({"type": "Step", "run": "r1", "text": 'Read "Draft"'})
    assert page.ran == ['window.noir.store.heard({"type": "Step", "run": "r1", "text": "Read \\"Draft\\""})']


def test_nothing_in_the_page_pretends_that_work_is_running():
    # A status may only say what is so. Nothing ticks on its own making up progress, and a
    # task becomes running, review or failed in one script only: the store, which sets
    # "running" when the engine takes a task and the rest in heard(), on what the engine says.
    for script in SCRIPTS:
        text = script.read_text(encoding="utf-8")
        # One clock only, in the kit: it rewrites how long ago a moment was and touches nothing else.
        assert "setInterval" not in text or script.name == "kit.js", script.name
        moves = re.findall(r'status\s*=\s*"(running|review|failed)"', text)
        assert not moves or script.name == "store.js", script.name
    kit = (workspace.PAGES / "kit.js").read_text(encoding="utf-8")
    clocks = re.findall(r"setInterval\(\(\) => \{(.*?)\}, 1000\);", kit)
    assert kit.count("setInterval") == 1 and len(clocks) == 1
    assert clocks[0].strip() == 'for (const node of document.querySelectorAll("[data-since]")) node.textContent = elapsed(Number(node.dataset.since));'
    store = (workspace.PAGES / "store.js").read_text(encoding="utf-8")
    # Since R1 (6 Dec 2026) every way a run ends goes through one function, `end`, reached from heard() on what the
    # engine said and from the window's own ends (closed, a task or agent gone); where the task then stands is
    # `settled`, from the versions there are and how the run ended. Nothing else makes a task review, incomplete or failed
    # but putting right, on opening, a saved task that already has a version in review.
    heard = store[store.index("  function heard(event) {"):store.index("  function end(run, how")]
    ending = store[store.index("  function end(run, how"):store.index("  function answerRun(")]
    launch = store[store.index("  async function launch("):store.index("  function heard(event) {")]
    right = store[store.index("  function putRight() {"):store.index("  async function checkRuntime() {")]
    assert "changed(end(run, how, event))" in heard and store.count("status = settled(") == ending.count("status = settled(") == 1
    assert 'return "review"' in ending and '{ incomplete: "incomplete", failed: "failed" }[how]' in ending
    assert store.count('status = "review"') == right.count('status = "review"') == 1 and 'version.state === "review"' in right
    assert store.count('status = "failed"') == store.count('status = "incomplete"') == 0
    assert store.count('status = "running"') == launch.count('status = "running"') == 1 and "await api.start(" in launch
    # Completed is the user's own word, given by approving the one version that is in review.
    approving = store[store.index("  function approve(taskId) {"):store.index("  function deleteArtifact(id) {")]
    assert store.count('status = "completed"') == approving.count('status = "completed"') == 1 and "inReview(taskId)" in approving
    # What a new workspace is given, and its introduction, claim no work: they make agents,
    # tasks and resources through the store like anyone else, and start a task the one way there is.
    for name in ("starter.js", "guide.js"):
        text = (workspace.PAGES / name).read_text(encoding="utf-8")
        assert not re.search(r"\.status\s*=[^=]", text) and "insert(" not in text and "heard(" not in text, name
        assert "api().start" not in text and "api.start" not in text, name
    assert "store.startTask(" in (workspace.PAGES / "starter.js").read_text(encoding="utf-8")


def test_the_casts_drawings_are_the_ones_the_script_draws():
    # web/parts.js is written by cast.py: a drawing changed in one and not the other shows here.
    assert cast.PARTS_FILE.read_text(encoding="utf-8") == cast.as_script(cast.parts())


def test_every_character_can_be_put_together_in_every_pose():
    drawn = cast.parts()
    known = set(cast.inks("brown", "noir")) | {"."}
    for style in cast.STYLES:
        for at in cast.PROPS:
            for pose in cast.POSES:
                rows = cast.compose(drawn, style, at, pose)
                assert len(rows) == cast.SIZE and all(len(row) == cast.SIZE for row in rows)
                assert set("".join(rows)) <= known
    assert set(cast.HAIRS) and all(len(inks) == 4 for inks in cast.HAIRS.values())
    assert all(len(inks) == 3 for inks in cast.COATS.values())
