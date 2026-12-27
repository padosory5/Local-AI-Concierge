"""A browser of Noir's own, signed in to by the user once (concierge/browser/own.py, 23 December 2026).

No test starts a browser. The browser is played by a stand-in at the only place Noir touches it: what finds and
starts it (`World`), and the line the driven one is told things over (`Line`), which answers as a browser would for
the few things Noir may tell it and fails the test on anything else. The made-up Canvas is the one the helper's
tests use (tests/test_browser_helper.py), answering in Python as tests/browser_helper.js answers in the helper's play.

What matters most is what it may never do: drive the window the user signs in on, ask the site anything before that
window is closed, ask for a cookie, visit a sign-in page with the driven browser, go on reading when signed out or
turned away, or load a file from anywhere but the site and where it keeps its files. And that the reading is the
helper's reading: the same questions in the same order, and the same things handed over, play for play."""

import base64
import json
import re
import shutil
import threading
import time
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from concierge.browser import own
from concierge.browser.own import OwnBrowser, PracticeOwn
from concierge.connections import AGREE_FIRST, CATALOG, NOTHING_TO_AGREE, OWN_NEEDS, Connections, MemoryKeys, canvas, canvas_whole
from tests.test_browser_helper import CANVAS, FILE, MAY_ASK, NOW, PLAYS, SITE, STORE, played, state, whole  # noqa: F401  (played is the helper's own play, a fixture)
from tests.test_connections import LINK, feed_get

PERSON_PAGE = "<html><title>Just a moment</title><div id='cf-challenge'>Verify you are human</div></html>"
WHOLE = whole("1", "2")
TABS_KEPT_IN = ("Sessions", "Sessions_Encrypted")  # where Chrome keeps the tabs it has open: the second since December 2026


class Canvas:
    """The made-up Canvas of tests/browser_helper.js, answering the same way. `made` says what it holds and how it answers."""

    def __init__(self, made):
        self.made = dict(made)
        self.asked: list[str] = []
        self.loaded: list[str] = []
        self.on_ask = None  # told as each question arrives: what a test looks at while the site is being asked

    @staticmethod
    def _json(data, link=""):
        return {"status": 200, "type": "basic", "link": link, "body": "while(1);" + json.dumps(data)}

    @staticmethod
    def _plain(status, body="", kind="basic"):
        return {"status": status, "type": kind, "link": "", "body": body}

    def answer(self, path: str) -> dict:
        made = self.made
        self.asked.append(path)
        if self.on_ask:
            self.on_ask(path)
        at = urlsplit(SITE + path)
        query = parse_qs(at.query)
        if made.get("down"):
            return {"error": True}
        how = made.get("how")
        if how == "signed_out":
            return self._plain(0, "", "opaqueredirect") if made.get("redirects") else self._plain(401, json.dumps({"status": "unauthenticated"}))
        if how == "person":
            return self._plain(403, PERSON_PAGE)
        if how == "slow":
            return self._plain(403, "403 Forbidden (Rate Limit Exceeded)")
        if how == "other":
            return self._plain(200, "<html><body>A site that is not Canvas</body></html>")
        if at.path == "/api/v1/users/self":
            return self._json({"id": "77", "name": "A made-up student"})
        if at.path == "/api/v1/courses":
            which, finished = query.get("enrollment_state", [""])[0], made.get("finished")
            if which == "completed" and finished == "refused":
                return self._plain(403, json.dumps({"status": "unauthorized"}))
            if which == "completed" and finished == "person":
                return self._plain(403, PERSON_PAGE)
            every = (finished or []) if which == "completed" else made["courses"]
            page, per = int(query.get("page", ["1"])[0]), made.get("per") or 50
            following = "https://elsewhere.test/api/v1/courses?page=2" if made.get("nextElsewhere") else f"{SITE}/api/v1/courses?enrollment_state={which}&page={page + 1}&per_page={per}"
            return self._json(every[(page - 1) * per:page * per], f'<{following}>; rel="next"' if len(every) > page * per else "")
        course = re.fullmatch(r"/api/v1/courses/(\d+)/(assignment_groups|modules|tabs|pages)", at.path)
        if course:
            one = made["lists"].get(course[1], {}).get(course[2])
            if one in ("signed_out", "person"):  # the sign-in ran out, or the site asked for a person, part-way through a reading
                return self._plain(401, json.dumps({"status": "unauthenticated"})) if one == "signed_out" else self._plain(403, PERSON_PAGE)
            return self._plain(403, json.dumps({"status": "unauthorized"})) if one == "refused" else self._plain(404, "{}") if one is None else self._json(one)
        file = re.fullmatch(r"/api/v1/courses/(\d+)/files/(\d+)", at.path)
        if file and made.get("files", {}).get(f"{file[1]}/{file[2]}") == "signed_out":
            return self._plain(401, json.dumps({"status": "unauthenticated"}))
        if file and made.get("files", {}).get(f"{file[1]}/{file[2]}"):
            return self._json(made["files"][f"{file[1]}/{file[2]}"])
        return self._plain(404, "{}")


class Line:
    """What the driven browser is told things over. It answers the few things Noir may tell a browser, and anything else
    fails the test that told it."""

    def __init__(self, world):
        self.world, self.page, self.streams = world, "", {}
        self.early, self.loaded = [list(one) for one in world.early], False
        # The blank page it starts on, whatever it opens again by itself, and what is no page of its own.
        self.pages = [{"targetId": "blank", "type": "page", "url": "about:blank"}, *({"targetId": f"old {n}", "type": "page", "url": url} for n, url in enumerate(world.kept)),
                      {"targetId": "worker", "type": "service_worker", "url": "about:worker"}]

    def send(self, method, params=None, session=""):
        params, world = params or {}, self.world
        world.told.append(method)
        if method == "Target.createTarget":
            self.page = params["url"]
            world.opened.append(params["url"])
            self.pages.append({"targetId": "T", "type": "page", "url": params["url"]})
            return {"targetId": "T"}
        if method == "Target.getTargets":
            if world.mute:
                raise own.Trouble(own.NOT_STARTED)
            return {"targetInfos": list(self.pages)}
        if method == "Target.closeTarget":
            assert params["targetId"] not in ("T", "worker"), "Noir's own page was closed, or something that is no page"
            self.pages = [one for one in self.pages if one["targetId"] != params["targetId"]]
            return {"success": True}
        if method == "Target.attachToTarget":
            return {"sessionId": "S"}
        if method == "Runtime.evaluate":
            text = params["expression"]
            script = next((one for one in own.SCRIPTS if text.startswith(one + "(")), None)
            assert script is not None and params.get("awaitPromise") and params.get("returnByValue"), "a script that is not one of the three"
            given = text[len(script) + 1:-1]
            if script is own.WHERE:
                at = urlsplit(self.page)
                if self.early:  # a page takes a moment: first it is nowhere yet, then it is still loading
                    return {"result": {"value": json.dumps(self.early.pop(0))}}
                self.loaded = True
                return {"result": {"value": json.dumps(["complete", world.lands or f"{at.scheme}://{at.netloc}"])}}
            assert self.loaded, "a script was run on a page that had not loaded"
            if script is own.KEEP_SIGN_IN:
                assert self.page in own.SETTINGS.values() and given == ""  # only on the browser's own settings page
                world.set += 1
                return {"result": {"value": json.dumps({"ok": world.keeps, "now": world.reads_back if world.reads_back is not None else 1 if world.keeps else 5})}}
            assert self.page == SITE + "/api/v1/users/self"  # asked from a page of the site, so of that site and no other
            return {"result": {"value": json.dumps(world.canvas.answer(json.loads(given)))}}
        if method == "Page.getFrameTree":
            return {"frameTree": {"frame": {"id": "F"}}}
        if method == "Network.loadNetworkResource":
            world.canvas.loaded.append(params["url"])
            at = urlsplit(params["url"])
            body = world.canvas.made.get("stores", {}).get(f"{at.scheme}://{at.netloc}{at.path}")
            if body is None:
                return {"resource": {"success": False, "httpStatusCode": 404}}
            self.streams["H"] = body.encode("latin1")
            return {"resource": {"success": True, "httpStatusCode": 200, "stream": "H"}}
        if method == "IO.read":
            data, self.streams[params["handle"]] = self.streams.get(params["handle"], b""), b""
            return {"data": base64.b64encode(data).decode("ascii"), "base64Encoded": True, "eof": True}
        if method == "IO.close":
            return {}
        raise AssertionError(f"the browser was told {method}")

    def kill(self):
        self.world.killed += 1

    def close(self):
        self.world.closed += 1
        if self.world.elsewhere:
            self.world.kept = [one["url"] for one in self.pages if one["type"] == "page"]


class Window:
    """The sign-in window: open until somebody closes it."""

    def __init__(self):
        self._closed, self.pid = threading.Event(), 0

    def wait(self, timeout=None):
        assert self._closed.wait(10 if timeout is None else timeout), "nobody closed the window"
        return 0

    def close(self):
        self._closed.set()


class World:
    """A stand-in for the browser on this computer: what finds and starts it, and the made-up Canvas it reaches. Nobody
    is signed in there until the user closes the window signed in."""

    def __init__(self, made=None, found=("Chrome", "chrome.exe")):
        self.canvas = Canvas({**(made or CANVAS), "how": "signed_out"})
        self.found, self.keeps, self.lands = found, True, ""
        self.early, self.reads_back = [], None  # what a page says of itself before it has loaded; what the setting reads back as
        self.starts, self.opened, self.told, self.windows, self.tabs_left = [], [], [], [], []
        self.closed = self.set = self.shuts = self.fronted = self.killed = 0
        self.elsewhere, self.kept = False, []  # a browser that also keeps its tabs somewhere Noir doesn't know of, and what it kept there
        self.others = []  # other browsers installed beside the first
        self.mute = False  # a browser that no longer answers when it is asked which pages are open

    def find(self, name=""):
        """What is installed: the one browser there is, or the one asked for by its name where there are more (`others`)."""
        return next((one for one in [self.found, *self.others] if one and (not name or one[0] == name)), None)

    def _start(self, what, profile):
        self.starts.append(what)
        folders = [Path(profile) / "Default" / name for name in TABS_KEPT_IN]
        self.tabs_left.append(any(one.exists() for one in folders))  # whether the tabs it had open were still there to be opened again
        for one in folders:
            one.mkdir(parents=True, exist_ok=True)  # a browser writes down the tabs it has open
            (one / "Tabs_1").write_text("a tab", encoding="utf-8")

    def window(self, exe, profile, address):
        self._start(("window", address), profile)
        self.windows.append(Window())
        if self.elsewhere:
            self.kept = [*self.kept, address, SITE + "/login", SITE + "/courses/1"]  # what the user had open when they closed it
        return self.windows[-1]

    def driven(self, exe, profile):
        self._start(("driven", ""), profile)
        return Line(self)

    def front(self, proc):
        self.fronted += 1

    def shut(self, proc):
        self.shuts += 1
        proc.close()

    def user_closes(self, signed=True):
        if signed:
            self.canvas.made.pop("how", None)
        self.windows[-1].close()


def until(done, seconds=5):
    end = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < end, "it never came"
        time.sleep(0.01)


def settled():
    """The sign-in's own thread is over: what Noir does once the window is closed (ask who is there, read, connect) is done."""
    until(lambda: not any(thread.name == "noir-own-sign-in" for thread in threading.enumerate()))


def browser(tmp_path, world, clock=None):
    clock = clock or [NOW]
    return OwnBrowser(tmp_path / "own", now=lambda: clock[0], starter=world, pause=lambda: None, nap=lambda: None, here=True)


def sign_in(mine, world, signed=True, meanwhile=None):
    """Open the sign-in window, let the user close it (signed in, or not), and hand back what Noir was then told."""
    said, over, before = [], threading.Event(), len(world.windows)
    began = mine.sign_in(SITE, lambda how, why, ok: (said.append((how, why, ok)), over.set()))
    if not began["ok"]:
        return began
    until(lambda: len(world.windows) > before or over.is_set())
    if meanwhile:
        meanwhile()
    if not over.is_set():
        world.user_closes(signed)
    assert over.wait(10)
    return said[0]


def paths(world):
    return [re.sub(r"\?.*", "", path) for path in world.canvas.asked]


# ------------------------------------------------------------ what the driven browser may be told


def test_what_the_driven_browser_may_be_told_is_a_short_fixed_list_with_no_cookie_no_typing_and_no_picture():
    assert own.MAY_SEND == {"Target.createTarget", "Target.attachToTarget", "Target.getTargets", "Target.closeTarget", "Runtime.evaluate", "Page.getFrameTree", "Network.loadNetworkResource", "IO.read", "IO.close", "Browser.close"}
    assert not any(re.search(r"cookie|Input\.|screenshot|Storage\.|Fetch\.|navigate|setCookie|credential", one, re.I) for one in own.MAY_SEND)
    world = World()
    driven = own.Driven(Line(world), nap=lambda: None)
    for method in ("Network.getCookies", "Network.getAllCookies", "Storage.getCookies", "Input.dispatchKeyEvent", "Input.insertText", "Page.captureScreenshot", "Page.navigate", "Network.setCookie", "Browser.getVersion"):
        with pytest.raises(own.Trouble):
            driven.send(method, {})
    assert world.told == []  # refused before the browser hears of it
    # The three scripts are the only ones run, and none of them reads a cookie, the page's words or what is typed.
    assert own.SCRIPTS == (own.ASK, own.WHERE, own.KEEP_SIGN_IN)
    assert not any(re.search(r"cookie|password|innerText|innerHTML|textContent|querySelector|localStorage|sessionStorage|click\(|keydown|document\.(?!readyState)", script) for script in own.SCRIPTS)
    assert 'redirect: "manual"' in own.ASK and 'method: "GET"' in own.ASK  # an answer that points somewhere else (the sign-in) is not followed
    tab = driven.at_site(SITE)
    with pytest.raises(own.Trouble):
        tab.run("(() => document.cookie)")
    with pytest.raises(own.Trouble):
        tab.run(str(own.WHERE) + " ")  # not even its own words written out again: only the three themselves
    assert tab.fetch("https://elsewhere.test/api/v1/users/self") == {"error": True} and tab.fetch("/courses/1/assignments/3") == {"error": True} and world.canvas.asked == []
    with pytest.raises(own.Trouble):
        driven.at_site("http://canvas.school.test")  # only https
    assert world.opened == [SITE + "/api/v1/users/self"]  # the one page ever opened at a site: one of its own list addresses


def test_the_sign_in_window_is_started_with_nothing_that_drives_it_and_a_reading_with_a_pipe_and_never_a_port(tmp_path):
    window = own.window_args("chrome.exe", tmp_path, SITE + "/")
    assert window[0] == "chrome.exe" and window[-2:] == ["--new-window", SITE + "/"] and f"--user-data-dir={tmp_path}" in window
    assert not any(re.search(r"remote-debugging|headless|enable-automation|load-extension|disable-web-security|user-agent|AutomationControlled", one) for one in window)
    driven = own.driven_args("chrome.exe", tmp_path, (11, 12))
    assert "--remote-debugging-pipe" in driven and "--remote-debugging-io-pipes=11,12" in driven and "--headless=new" in driven and driven[-1] == "about:blank"
    # Never a port another program on the computer could reach, and nothing that makes it look like a browser nobody drives.
    assert not any(re.search(r"remote-debugging-port|remote-allow-origins|user-agent|AutomationControlled|disable-web-security|ignore-certificate", one) for one in [*window, *driven])
    assert f"--user-data-dir={tmp_path}" in driven  # Noir's own profile: never the one the user's everyday browser has


# ------------------------------------------------------------ the reading is the helper's reading

SAME = ("reads", "signed out", "sent to the sign-in", "not canvas", "pages", "a next page elsewhere", "one list refused", "terms", "between terms", "ended lately", "ended and shut", "signed out at the menu", "a person at the pages",
        "finished refused", "finished asks for a person",
        "turned away", "slowed", "unreached")


def before_a_mark(rows):
    return rows[:next((at for at, row in enumerate(rows) if "mark" in row), len(rows))]


@pytest.mark.parametrize("name", SAME)
def test_it_asks_what_the_helper_asks_and_hands_over_what_the_helper_hands_over(played, name):
    theirs, site = played[name], Canvas(PLAYS[name]["canvas"])
    heard = []
    how, me = own.signed_in(site.answer, SITE, lambda: None)
    if how == "ok":
        how, _ = own.whole_reading(site.answer, SITE, heard.append, NOW.timestamp() * 1000, lambda: None, me=me)
    assert site.asked == [row["url"].replace(SITE, "") for row in before_a_mark(theirs["asked"])]  # the same questions, in the same order
    for kind in ("course", "read"):
        assert [one for one in heard if one["type"] == kind] == [row for row in before_a_mark(theirs["toNoir"]) if row.get("type") == kind], kind
    assert how == state(theirs)  # and it ends the same way: read, signed out, turned away, slowed, not the site, or not reached
    assert all(MAY_ASK.match(SITE + path) for path in site.asked)
    assert not any(re.search(r"/assignments/\d+|/quizzes|/submissions|/pages/|/discussion_topics/\d+", path) for path in site.asked)  # never one thing by itself: the site counts that as opening it


@pytest.mark.parametrize("name, typed", [("typed", True), ("typed and not agreed", False)])
def test_what_the_student_typed_is_handed_over_as_the_helper_hands_it_over_and_only_after_their_yes(played, name, typed):
    site, heard = Canvas(PLAYS[name]["canvas"]), []
    assert own.whole_reading(site.answer, SITE, heard.append, NOW.timestamp() * 1000, lambda: None, typed)[0] == "read"
    assert [one for one in heard if one["type"] == "course"] == [row for row in before_a_mark(played[name]["toNoir"]) if row.get("type") == "course"]
    assert ("I don't buy it" in json.dumps(heard)) is typed and "Somebody else" not in json.dumps(heard) and "quiz: 4" not in json.dumps(heard)


def test_a_next_page_is_followed_only_to_one_of_the_sites_own_list_addresses():
    assert own.following(SITE, f'<{SITE}/api/v1/courses?page=2&per_page=50>; rel="next", <{SITE}/api/v1/courses?page=9>; rel="last"') == "/api/v1/courses?page=2&per_page=50"
    assert own.following(SITE, '</api/v1/courses?page=2>; rel="next"') == "/api/v1/courses?page=2"
    for elsewhere in ('<https://elsewhere.test/api/v1/courses?page=2>; rel="next"', f'<{SITE.replace("https", "http")}/api/v1/courses?page=2>; rel="next"', f'<{SITE}/login?next=2>; rel="next"',
                      f'<{SITE}:8443/api/v1/courses?page=2>; rel="next"', f'<{SITE}/api/v1/courses?page=2>; rel="prev"', "", "nonsense"):
        assert own.following(SITE, elsewhere) == "", elsewhere


# ------------------------------------------------------------ signing in, in a window nothing drives


def test_nothing_is_asked_of_the_site_until_the_user_has_signed_in_and_closed_the_window_and_then_everything_is_read(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    seen = {}

    def while_open():
        seen.update(asked=list(world.canvas.asked), starts=list(world.starts), opened=list(world.opened), state=mine.status()["state"], kept=mine.handed("canvas")[0])

    assert sign_in(mine, world, meanwhile=while_open) == ("read", "", True)
    # While the window was open: the one thing done was the browser's own setting, on its own settings page. The site was asked nothing.
    assert seen == {"asked": [], "starts": [("driven", ""), ("window", SITE + "/")], "opened": [own.SETTINGS["Chrome"]], "state": "signing", "kept": None}
    # Closed, and signed in: the site is asked who is there, then for the lists, each from a page on one of its own list addresses.
    assert world.starts == [("driven", ""), ("window", SITE + "/"), ("driven", "")] and world.opened[1:] == [SITE + "/api/v1/users/self"]
    assert paths(world) == WHOLE and world.closed == 2  # every driven browser was closed again
    assert set(world.told) <= own.MAY_SEND
    handed, files = mine.handed("canvas")
    assert handed["site"] == SITE and handed["helper"] == own.VERSION and [course["code"] for course in handed["courses"]] == ["BIO 201", "MATH 240"] and files == {}
    assert canvas_whole.usable(handed) and len(canvas_whole.items_of(handed, NOW)["items"]) == 3  # what reads a course site whole works on it as it is
    told = mine.status()
    assert told == {"here": True, "browser": "Chrome", "site": SITE, "host": "canvas.school.test", "state": "read", "says": "Read", "at": "2026-12-23T09:00:00Z", "why": "", "every": own.EVERY_SECONDS}
    # The tabs the browser had open are forgotten before every start: the driven one never opens a page the user had open.
    assert world.tabs_left == [False, False, False]
    # Nothing of the sign-in is anywhere in what Noir keeps: only the site, the browser's name, and that it was set to keep a sign-in.
    assert json.loads((tmp_path / "own" / own.KEPT).read_text(encoding="utf-8")) == {"prepared": ["Chrome"], "site": SITE, "browser": "Chrome"}


def test_every_folder_a_browser_keeps_its_tabs_in_is_forgotten_and_the_sign_in_is_not(tmp_path):
    """The user's own report (26 December 2026): Sign in again opened a dozen windows. Chrome had begun to keep its tabs in a
    second folder, which was not cleared, so every reading left a window behind and the next start opened them all."""
    own.forget_tabs(tmp_path / "nothing there yet")
    inside = tmp_path / "Default"
    for name in ("Sessions", "Sessions_Encrypted", "Sessions_whatever comes next", "Session Storage", "Network", "Local Storage"):
        (inside / name).mkdir(parents=True)
        (inside / name / "kept").write_text("x", encoding="utf-8")
    (inside / "Preferences").write_text("{}", encoding="utf-8")
    own.forget_tabs(tmp_path)
    assert sorted(one.name for one in inside.iterdir()) == ["Local Storage", "Network", "Preferences", "Session Storage"]  # Network is where the sign-in is
    assert all((inside / name / "kept").is_file() for name in ("Session Storage", "Network", "Local Storage"))


@pytest.mark.parametrize("held_for, gone", [(2, True), (99, False)])
def test_tabs_a_browser_still_holds_as_it_ends_are_tried_again_a_moment_later_and_not_for_ever(tmp_path, monkeypatch, held_for, gone):
    (tmp_path / "Default" / "Sessions_Encrypted").mkdir(parents=True)
    real, tries, naps = own.shutil.rmtree, [], []

    def held(path, **more):
        tries.append(path)
        if len(tries) > held_for:
            real(path, **more)

    monkeypatch.setattr(own.shutil, "rmtree", held)
    monkeypatch.setattr(own.time, "sleep", naps.append)
    own.forget_tabs(tmp_path)
    assert (tmp_path / "Default" / "Sessions_Encrypted").exists() is not gone
    assert len(tries) == (held_for + 1 if gone else 5) and len(naps) == len(tries) - 1


def test_tabs_kept_somewhere_noir_does_not_know_of_never_pile_up(tmp_path):
    world, clock = World(), [NOW]
    world.elsewhere = True
    mine = browser(tmp_path, world, clock)
    assert sign_in(mine, world)[0] == "read"
    # What the user had open is closed by the very first reading, and so is each reading's own by the next: one page is ever left.
    assert world.kept == [SITE + "/api/v1/users/self"]
    for _ in range(12):
        mine.want(read=True)
        assert mine.turn() is True and world.kept == [SITE + "/api/v1/users/self"]
    assert sign_in(mine, world)[0] == "read" and world.kept == [SITE + "/api/v1/users/self"]  # and after signing in again


def test_a_browser_that_no_longer_answers_is_still_ended(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    world.mute = True
    assert sign_in(mine, world)[0] == "read" and world.closed == 2  # its settings, and the reading: both were ended


def test_a_window_closed_before_signing_in_is_one_question_and_nothing_is_kept(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    assert sign_in(mine, world, signed=False) == ("signed_out", "", False)
    assert paths(world) == ["/api/v1/users/self"]  # who is there, and no more
    assert mine.status()["state"] == "none" and mine.handed("canvas") == (None, {}) and not (tmp_path / "own" / "sites").exists()
    assert not (tmp_path / "own" / "status.json").exists()  # not even how it went is written down
    assert "site" not in json.loads((tmp_path / "own" / own.KEPT).read_text(encoding="utf-8"))
    assert mine.turn() is False and paths(world) == ["/api/v1/users/self"]  # and nothing reads by itself afterwards


def test_a_sign_in_page_reached_by_redirect_is_not_followed_and_counts_as_signed_out(tmp_path):
    world = World({**CANVAS, "redirects": True})
    mine = browser(tmp_path, world)
    assert sign_in(mine, world, signed=False) == ("signed_out", "", False) and paths(world) == ["/api/v1/users/self"]


def test_giving_up_closes_the_window_and_the_site_is_asked_nothing(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    assert sign_in(mine, world, meanwhile=mine.cancel) == ("given_up", "", False)
    assert world.shuts == 1 and world.canvas.asked == [] and world.starts == [("driven", ""), ("window", SITE + "/")] and mine.status()["state"] == "none"
    mine.cancel()  # with no window open, giving up does nothing
    assert world.shuts == 1


def test_one_sign_in_window_at_a_time_and_it_can_be_brought_forward(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    second = {}

    def while_open():
        second.update(mine.sign_in(SITE, lambda *said: None))
        mine.show()

    assert sign_in(mine, world, meanwhile=while_open)[0] == "read"
    assert second == {"ok": False, "why": own.ALREADY_SIGNING} and world.fronted == 1 and len(world.windows) == 1


def test_the_browser_is_set_to_keep_a_sign_in_once_and_one_that_wont_be_set_opens_no_window(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    assert sign_in(mine, world)[0] == "read" and world.set == 1
    assert sign_in(mine, world)[0] == "read" and world.set == 1  # set once: the second sign-in goes straight to the window
    assert world.starts == [("driven", ""), ("window", SITE + "/"), ("driven", ""), ("window", SITE + "/"), ("driven", "")]
    # A browser that won't take the setting: a sign-in there wouldn't last, so no window opens and the site is asked nothing.
    other = World()
    other.keeps = False
    stubborn = browser(tmp_path / "other", other)
    assert sign_in(stubborn, other) == ("failed", own.NOT_KEPT, False)
    assert other.windows == [] and other.canvas.asked == [] and other.opened == [own.SETTINGS["Chrome"]]
    # Tried again once it will: the tabs that first try left are forgotten before the browser is started on its settings.
    other.keeps = True
    assert sign_in(stubborn, other)[0] == "read" and other.tabs_left == [False, False, False, False] and other.set == 25 + 1
    # Said to be set, and reading back as something else: not set.
    lying = World()
    lying.reads_back = 5
    assert sign_in(browser(tmp_path / "lying", lying), lying) == ("failed", own.NOT_KEPT, False) and lying.windows == []


def test_no_browser_or_another_system_is_said_and_nothing_is_started(tmp_path):
    world = World(found=None)
    mine = browser(tmp_path, world)
    assert mine.sign_in(SITE, lambda *said: None) == {"ok": False, "why": own.NO_BROWSER} and mine.status()["state"] == "no_browser"
    elsewhere = OwnBrowser(tmp_path / "mac", starter=world, here=False)
    assert elsewhere.sign_in(SITE, lambda *said: None) == {"ok": False, "why": own.NOT_HERE_YET} and elsewhere.status()["state"] == "not_here" and elsewhere.turn() is False
    assert mine.sign_in("http://canvas.school.test", lambda *said: None)["ok"] is False and mine.sign_in(SITE + "/login", lambda *said: None)["ok"] is False
    assert world.starts == []


def test_an_address_that_leads_to_another_site_is_said_and_nothing_is_asked_there(tmp_path):
    world = World()
    world.lands = "https://login.elsewhere.test"
    mine = browser(tmp_path, world)
    how, why, signed = sign_in(mine, world)
    assert (how, signed) == ("moved", False) and why == own.MOVED.format(host="login.elsewhere.test") and world.canvas.asked == []


# ------------------------------------------------------------ reading by itself


def test_it_reads_again_only_when_half_an_hour_has_gone_by_or_noir_asks(tmp_path):
    world, clock = World(), [NOW]
    mine = browser(tmp_path, world, clock)
    sign_in(mine, world)
    world.canvas.asked.clear()
    clock[0] = NOW + timedelta(minutes=29)
    assert mine.turn() is False and world.canvas.asked == []
    clock[0] = NOW + timedelta(minutes=31)
    assert mine.turn() is True and paths(world) == WHOLE and mine.status()["at"] == "2026-12-23T09:31:00Z"
    assert mine.turn() is False  # and not again until another half hour
    mine.want(read=True)  # Noir asks: read now
    assert mine.turn() is True and paths(world) == WHOLE * 2 and mine.turn() is False
    assert world.tabs_left == [False] * len(world.starts)


@pytest.mark.parametrize("how, stands, asks_later", [("signed_out", "signed_out", False), ("person", "stopped", False), ("slow", "slow", True), ("other", "not_it", False)])
def test_signed_out_or_turned_away_it_asks_one_question_and_then_nothing_by_itself(tmp_path, how, stands, asks_later):
    world, clock = World(), [NOW]
    mine = browser(tmp_path, world, clock)
    sign_in(mine, world)
    before = mine.handed("canvas")[0]
    world.canvas.made["how"] = how
    world.canvas.asked.clear()
    clock[0] = NOW + timedelta(minutes=31)
    assert mine.turn() is True and paths(world) == ["/api/v1/users/self"] and mine.status()["state"] == stands
    assert mine.handed("canvas")[0] == before  # what was read before stays
    for minutes in (40, 62):  # nothing more by itself: not at the next half hour either
        clock[0] = NOW + timedelta(minutes=minutes)
        assert mine.turn() is False
    clock[0] = NOW + timedelta(minutes=95)  # past the hour a site that asked for fewer requests is left alone for
    assert mine.turn() is asks_later
    world.canvas.asked.clear()
    mine.want(read=True)  # the user asks: tried once, with one question
    assert mine.turn() is True and paths(world) == ["/api/v1/users/self"] and mine.status()["state"] == stands
    # Signed in again in the window, it reads again.
    world.canvas.asked.clear()
    assert sign_in(mine, world)[0] == "read" and paths(world) == WHOLE and mine.status()["state"] == "read"


def test_a_site_that_cant_be_reached_is_tried_again_at_the_next_half_hour(tmp_path):
    world, clock = World(), [NOW]
    mine = browser(tmp_path, world, clock)
    sign_in(mine, world)
    world.canvas.made["down"] = True
    clock[0] = NOW + timedelta(minutes=31)
    assert mine.turn() is True and mine.status()["state"] == "unreached"
    clock[0] = NOW + timedelta(minutes=45)
    assert mine.turn() is False
    world.canvas.made.pop("down")
    clock[0] = NOW + timedelta(minutes=62)
    assert mine.turn() is True and mine.status()["state"] == "read"


def test_while_the_sign_in_window_is_open_nothing_is_read(tmp_path):
    world, clock = World(), [NOW]
    mine = browser(tmp_path, world, clock)
    sign_in(mine, world)
    clock[0] = NOW + timedelta(minutes=31)
    turned = []
    sign_in(mine, world, meanwhile=lambda: turned.append(mine.turn()))
    assert turned == [False]


# ------------------------------------------------------------ a file an assignment links to

WANTED = {"site": SITE, "course": "1", "file": "5"}


def with_files(tmp_path, files, stores=None):
    world = World({**CANVAS, "files": files, "stores": stores or {}})
    mine = browser(tmp_path, world)
    sign_in(mine, world)
    world.canvas.asked.clear()
    return world, mine


def test_a_file_is_fetched_on_noirs_ask_from_where_the_site_says_it_is(tmp_path):
    world, mine = with_files(tmp_path, {"1/5": FILE}, {f"{STORE}/files/5/download": "%PDF-made"})
    mine.want(files=[WANTED, WANTED, {"site": SITE, "course": "1/../2", "file": "5"}, {"site": SITE, "course": "1", "file": "5?x=1"}, {"site": "https://other.school.test", "course": "1", "file": "5"}])
    assert mine.turn() is True
    assert world.canvas.asked == ["/api/v1/users/self", "/api/v1/courses/1/files/5"]  # who is there, then where the file is: asked of the site itself, once
    assert world.canvas.loaded == [f"{STORE}/files/5/download?token=made-up"]
    assert world.told.count("Network.loadNetworkResource") == world.told.count("IO.close") == 1  # the file's stream is closed again
    kept = mine.handed("canvas")[1]["1/5"]
    assert kept["name"] == "Lab 3 handout.pdf" and Path(kept["path"]).read_bytes() == b"%PDF-made" and (tmp_path / "own") in Path(kept["path"]).parents
    world.canvas.asked.clear()
    mine.want(files=[WANTED])  # fetched already: asked for no more
    assert mine.turn() is False and world.canvas.asked == []


@pytest.mark.parametrize("record, why", [({**FILE, "url": "https://files.elsewhere.test/5"}, own.ELSEWHERE), ({**FILE, "url": "http://cluster.inscloudgate.net/files/5"}, "The site didn't say where this file is."),
                                         ({**FILE, "url": "https://inscloudgate.net.elsewhere.test/5"}, own.ELSEWHERE), ({**FILE, "size": 50_000_000}, "It is too big for Noir to keep."),
                                         ({**FILE, "locked_for_user": True}, "The file is locked for now."), (None, "The site no longer has this file.")])
def test_a_file_kept_anywhere_else_or_too_big_or_gone_is_not_loaded_and_why_is_kept(tmp_path, record, why):
    world, mine = with_files(tmp_path, {"1/5": record} if record else {}, {"https://files.elsewhere.test/5": "never read"})
    mine.want(files=[WANTED])
    assert mine.turn() is True and world.canvas.loaded == [] and mine.handed("canvas")[1]["1/5"]["failed"] == why
    mine.want(files=[WANTED])
    assert mine.turn() is False  # said once: not asked for again by itself
    world.canvas.made["files"], world.canvas.made["stores"] = {"1/5": FILE}, {f"{STORE}/files/5/download": "%PDF-made"}
    mine.again(SITE, "1", "5")  # the user asks for it once more
    assert mine.turn() is True and Path(mine.handed("canvas")[1]["1/5"]["path"]).read_bytes() == b"%PDF-made"


def test_files_wait_while_signed_out(tmp_path):
    world, mine = with_files(tmp_path, {"1/5": FILE}, {f"{STORE}/files/5/download": "%PDF-made"})
    world.canvas.made["how"] = "signed_out"
    mine.want(read=True, files=[WANTED])
    assert mine.turn() is True and world.canvas.asked == ["/api/v1/users/self"] and world.canvas.loaded == [] and mine.handed("canvas")[1] == {}
    mine.want(files=[WANTED])
    assert mine.turn() is False  # signed out, nothing is asked for a file either


def test_removing_it_deletes_the_browsers_own_folder_and_what_was_read(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    sign_in(mine, world)
    assert (tmp_path / "own" / "profiles" / "chrome").is_dir() and (tmp_path / "own" / "sites").is_dir()
    mine.remove()
    assert not (tmp_path / "own").exists() and mine.status()["state"] == "none" and mine.handed("canvas") == (None, {}) and mine.turn() is False


@pytest.mark.parametrize("asks", ["a reading", "a look", "a file"])
def test_once_it_is_being_forgotten_nothing_more_of_it_is_kept(tmp_path, asks):
    """Disconnected while it reads, whatever it was in the middle of: nothing it still hears is written down."""
    world, mine = with_files(tmp_path, {"1/5": FILE}, {f"{STORE}/files/5/download": "%PDF-made"})
    kept = lambda: {str(path): path.read_bytes() for path in (tmp_path / "own").rglob("*.json")}  # noqa: E731
    was, waits = kept(), []

    def pause():
        waits.append(1)
        mine._leaving = len(waits) >= 2 or asks != "a reading"

    mine._waits = pause
    {"a reading": lambda: mine.want(read=True), "a look": lambda: mine.look(SITE, "1"), "a file": lambda: mine.want(files=[WANTED])}[asks]()
    assert mine.turn() is True and waits
    mine._say(SITE, "read")
    with pytest.raises(own.Trouble):
        mine._hear({"type": "file", "site": SITE, "course": "1", "file": "9", "failed": "made up"})
    assert kept() == was
    mine._waits = lambda: None
    mine._leaving = True  # a removal that was given up on: signed in to again, it reads and keeps as ever
    assert sign_in(mine, world)[2] is True and mine._leaving is False


@pytest.mark.parametrize("asks", ["a reading", "a look", "a file"])
def test_what_comes_back_once_it_is_being_forgotten_is_kept_nowhere(tmp_path, asks):
    """Disconnected while the last answer is on its way: it arrives, and is written down by nobody."""
    ask = {"a reading": lambda mine: mine.want(read=True), "a look": lambda mine: mine.look(SITE, "1"), "a file": lambda mine: mine.want(files=[WANTED])}[asks]
    world, mine = with_files(tmp_path / "whole", {"1/5": FILE}, {f"{STORE}/files/5/download": "%PDF-made"})
    ask(mine)
    assert mine.turn() is True
    last = len(world.canvas.asked)  # how many questions it takes

    world, mine = with_files(tmp_path / "left", {"1/5": FILE}, {f"{STORE}/files/5/download": "%PDF-made"})
    sites = tmp_path / "left" / "own" / "sites"
    ask(mine)

    def asked(path):
        if len(world.canvas.asked) == last:
            mine._leaving = True
            shutil.rmtree(sites)

    world.canvas.on_ask = asked
    mine.turn()
    assert mine._leaving and not sites.exists()


def test_a_reading_that_can_not_be_written_down_is_not_begun_again_at_every_look(tmp_path):
    world, clock = World(), [NOW]
    mine = browser(tmp_path, world, clock)
    sign_in(mine, world)
    clock[0] = NOW + timedelta(hours=1)
    mine._host.hear = lambda message: None  # the disk is full: how it went is never written
    assert mine.turn() is True and mine.turn() is False
    clock[0] = NOW + timedelta(hours=2)
    assert mine.turn() is True  # and at the next half hour it is tried again


def test_what_was_asked_for_was_tried_however_that_went(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    sign_in(mine, world)
    mine._run = lambda *a, **k: (_ for _ in ()).throw(OSError("no room"))
    mine.want(read=True)
    with pytest.raises(OSError):
        mine.turn()
    assert mine.turn() is False


def test_the_browser_that_was_signed_in_with_is_the_one_found_and_only_noirs_own_is_ended(monkeypatch):
    monkeypatch.setattr(own, "_installed", lambda env=None: [("Chrome", "chrome.exe"), ("Edge", "msedge.exe")])
    there = own.Chromium()
    assert there.find() == ("Chrome", "chrome.exe") and there.find("Edge") == ("Edge", "msedge.exe") and there.find("Brave") is None
    ended = []
    pipe = own.Pipe.__new__(own.Pipe)
    pipe.proc = type("Program", (), {"kill": lambda self: ended.append(True)})()
    pipe.kill()
    assert ended == [True]


# ------------------------------------------------------------ what planting faults found no test for (23 December 2026)


def answering(status, body="", kind="basic", **more):
    return lambda path: {"status": status, "type": kind, "link": "", "body": body, **more}


@pytest.mark.parametrize("status, body, how", [
    (429, "", "slow"), (403, "403 Forbidden (Rate Limit Exceeded)", "slow"), (403, '{"status": "unauthorized"}', "refused"), (404, "{}", "gone"),
    (500, "", "unreached"), (503, "<html>Service unavailable</html>", "unreached"), (418, "", "not_it"), (200, "<html>A page that is not a list</html>", "not_it"), (200, "7", "not_it"),
    (200, PERSON_PAGE, "stopped"), (403, PERSON_PAGE, "stopped"), (401, "", "signed_out"), (302, "", "signed_out"),
    # A list that only speaks of such a check (a quiz named for one) is a list.
    (200, 'while(1);[{"name": "Reading 4: are you a human, or a captcha?"}]', "ok")])
def test_how_one_answer_of_the_site_is_taken(status, body, how):
    got = own.ask(answering(status, body), SITE, "/api/v1/courses", lambda: None)
    assert got["how"] == how and (got.get("why") == own.PERSON) == (how == "stopped")
    assert own.ask(answering(0, "", "opaqueredirect"), SITE, "/api/v1/courses", lambda: None)["how"] == "signed_out"
    assert own.ask(lambda path: {"error": True}, SITE, "/api/v1/courses", lambda: None)["how"] == "unreached"
    assert own.ask(answering("200", "[]"), SITE, "/api/v1/courses", lambda: None)["how"] == "not_it"
    assert own.ask(answering(200, "", long=True), SITE, "/api/v1/courses", lambda: None)["how"] == "not_it"  # an answer too long to take


def test_what_is_no_list_is_no_list_and_someone_the_site_does_not_name_is_not_signed_in():
    an_object = answering(200, 'while(1);{"errors": [{"message": "no"}]}')
    assert own.listed(an_object, SITE, "/api/v1/courses", lambda: None) == {"how": "not_it", "why": "", "rows": []}
    assert own.whole_reading(an_object, SITE, lambda said: pytest.fail("nothing is handed over"), NOW.timestamp() * 1000, lambda: None) == ("not_it", "")
    assert own.signed_in(an_object, SITE, lambda: None) == ("not_it", "")  # it answered, and named nobody
    assert own.signed_in(answering(200, "[]"), SITE, lambda: None) == ("not_it", "")
    assert own.signed_in(answering(200, 'while(1);{"id": 77}'), SITE, lambda: None) == ("ok", "77")  # who it is, by the site's own number


def reading(made):
    site, heard = Canvas({"courses": [], "lists": {}, **made}), []
    ended = own.whole_reading(site.answer, SITE, heard.append, NOW.timestamp() * 1000, lambda: None)
    return [re.sub(r"\?.*", "", path) for path in site.asked], heard, ended


def test_a_course_not_open_yet_is_not_read_and_a_quiz_is_said_however_the_site_says_it():
    work = [{"id": "5", "name": "Quiz 2", "submission_types": ["online_quiz"]}, {"id": "6", "name": "Quiz 3", "is_quiz_assignment": True, "submission_types": ["none"]}, {"id": "7", "name": "Essay", "submission_types": ["online_upload"]}]
    asked, heard, ended = reading({"courses": [{"id": "1", "name": "Open", "course_code": "OPEN 1"}, {"id": "9", "name": "Not yet", "course_code": "LATER 9", "access_restricted_by_date": True}],
                                   "lists": {"1": {"assignment_groups": [{"id": "3", "name": "Work", "assignments": work}], "modules": []}, "9": {"assignment_groups": [], "modules": []}}})
    assert ended == ("read", "") and asked == whole("1")[1:]
    assert [one["course"]["id"] for one in heard if one["type"] == "course"] == ["1"] and heard[-1]["listed"] == ["1", "9"]  # named, so that what was read of it before is kept; nothing of it is handed over
    assert [one["quiz"] for one in heard[0]["course"]["groups"][0]["assignments"]] == [True, True, False]


@pytest.mark.parametrize("which, how, ended", [("assignment_groups", "signed_out", ("signed_out", "")), ("modules", "signed_out", ("signed_out", "")), ("tabs", "signed_out", ("signed_out", "")), ("pages", "signed_out", ("signed_out", "")),
                                               ("assignment_groups", "person", ("stopped", own.PERSON)), ("modules", "person", ("stopped", own.PERSON)), ("tabs", "person", ("stopped", own.PERSON)), ("pages", "person", ("stopped", own.PERSON))])
def test_a_reading_ends_where_the_sign_in_ran_out_or_the_site_asked_for_a_person(which, how, ended):
    asked, heard, said = reading({"courses": [{"id": "1", "name": "One"}, {"id": "2", "name": "Two"}],
                                  "lists": {"1": {"assignment_groups": [], "modules": [], which: how}, "2": {"assignment_groups": [], "modules": []}}})
    assert said == ended and asked[-1] == f"/api/v1/courses/1/{which}" and not any("/courses/2/" in path for path in asked)  # nothing more is asked
    assert heard == []  # and nothing is said to be read: what was read before stays


def test_a_page_is_asked_from_only_once_it_has_loaded_at_the_site(tmp_path):
    world = World()
    world.early = [["loading", "null"], ["complete", "null"], ["loading", SITE]]  # nowhere yet, then a blank page, then the site's page still loading
    assert sign_in(browser(tmp_path, world), world) == ("read", "", True) and paths(world) == WHOLE


def test_the_card_is_told_when_the_window_has_closed_before_the_site_is_asked_anything(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    seen, over = [], threading.Event()
    assert mine.sign_in(SITE, lambda *said: over.set(), lambda: seen.append((mine.status()["state"], mine.status()["says"], list(world.canvas.asked))))["ok"]
    until(lambda: world.windows)
    assert seen == [] and mine.status()["state"] == "signing"
    world.user_closes()
    assert over.wait(10) and seen == [("checking", own.STATES["checking"], [])]


def test_only_an_address_noir_can_open_gets_a_window_and_noir_closing_closes_it(tmp_path):
    world = World()
    mine = browser(tmp_path, world)
    for address in ("http://canvas.school.test", SITE + "/login", "canvas.school.test", "https://user:word@canvas.school.test", "file:///C:/Users"):
        assert mine.sign_in(address, lambda *said: None) == {"ok": False, "why": own.NOT_A_SITE}, address
    assert world.starts == []
    assert sign_in(mine, world, meanwhile=mine.stop) == ("given_up", "", False) and world.shuts == 1 and world.canvas.asked == []  # Noir closed while the window was open


def test_another_browser_than_the_one_signed_in_to_is_not_read_with(tmp_path):
    world, clock = World(), [NOW]
    mine = browser(tmp_path, world, clock)
    sign_in(mine, world)
    starts, asked = list(world.starts), list(world.canvas.asked)
    world.found = ("Edge", "msedge.exe")  # the one signed in to was removed from the computer: nobody is signed in to this one
    clock[0] = NOW + timedelta(minutes=31)
    assert mine.turn() is True and mine.status()["state"] == "signed_out" and mine.status()["browser"] == "Edge"
    assert world.starts == starts and world.canvas.asked == asked  # it was not started, and the site was asked nothing


def test_a_file_at_the_site_itself_is_fetched(tmp_path):
    world, mine = with_files(tmp_path, {"1/5": {**FILE, "url": f"{SITE}/files/5/download?verifier=made-up"}}, {f"{SITE}/files/5/download": "%PDF-at-the-site"})
    mine.want(files=[WANTED])
    assert mine.turn() is True and Path(mine.handed("canvas")[1]["1/5"]["path"]).read_bytes() == b"%PDF-at-the-site"


@pytest.mark.parametrize("stores, why", [({f"{STORE}/files/5/download": ""}, "It came with nothing in it."), ({f"{STORE}/files/other": "x"}, "The file couldn't be fetched from where the site keeps it.")])
def test_a_file_that_comes_empty_or_not_at_all_is_not_kept_and_why_is_said(tmp_path, stores, why):
    world, mine = with_files(tmp_path, {"1/5": FILE}, stores)
    mine.want(files=[WANTED])
    assert mine.turn() is True and len(world.canvas.loaded) == 1 and mine.handed("canvas")[1]["1/5"] == {"failed": why, "when": "2026-12-23T09:00:00Z"}


def test_a_file_bigger_than_its_own_record_said_is_not_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(own, "MOST_FILE_BYTES", 1000)
    world, mine = with_files(tmp_path, {"1/5": {**FILE, "size": 10}}, {f"{STORE}/files/5/download": "x" * 1001})
    mine.want(files=[WANTED])
    assert mine.turn() is True and len(world.canvas.loaded) == 1 and mine.handed("canvas")[1]["1/5"]["failed"] == "It is too big for Noir to keep."


def test_the_sign_in_running_out_while_files_are_fetched_ends_the_fetching(tmp_path):
    world, mine = with_files(tmp_path, {"1/5": "signed_out", "1/6": FILE}, {f"{STORE}/files/5/download": "%PDF-made"})
    mine.want(files=[WANTED, {**WANTED, "file": "6"}])
    assert mine.turn() is True and world.canvas.asked == ["/api/v1/users/self", "/api/v1/courses/1/files/5"]  # the second is not asked for
    assert mine.status()["state"] == "signed_out" and mine.handed("canvas")[1] == {} and world.canvas.loaded == []  # and nothing is said of a file that was never looked at


def test_files_are_not_asked_for_after_a_reading_that_was_turned_away(tmp_path):
    world, mine = with_files(tmp_path, {"1/5": FILE}, {f"{STORE}/files/5/download": "%PDF-made"})
    world.canvas.made["finished"] = "person"  # the site asks for a person part-way through the reading
    mine.want(read=True, files=[WANTED])
    assert mine.turn() is True and mine.status()["state"] == "stopped"
    assert not any("/files/" in path for path in world.canvas.asked) and world.canvas.loaded == [] and mine.handed("canvas")[1] == {}


# ------------------------------------------------------------ as a way in to Canvas


def home(tmp_path, world=None, clock=None, get=None):
    world, clock = world or World(), clock or [NOW]
    keys = MemoryKeys()
    mine = Connections(path=tmp_path / "connections.json", keys=keys, get=get or feed_get(), now=lambda: clock[0], own=browser(tmp_path, world, clock))
    return mine, world, keys, clock


def place(mine):
    return next(one for one in mine.listing()["connections"] if one["key"] == "canvas")


def connect(mine, world, signed=True, address="canvas.school.test", meanwhile=None):
    before = len(world.windows)
    done = mine.connect("canvas", "own", {"address": address, "agreed": True})
    if not done.get("waiting"):
        return done
    until(lambda: len(world.windows) > before)
    if meanwhile:
        meanwhile()
    world.user_closes(signed)
    settled()
    return done


def test_canvas_declares_noirs_own_browser_first_and_says_what_it_does_before_anything_opens():
    way = CATALOG["canvas"].ways[0]
    assert way.key == canvas.OWN == "own" and way.own and way.whole and not way.helper and not way.signs_in and way.states and way.news and way.holds == ("link",)
    assert [(setting.slot, setting.kind) for setting in way.settings] == [("address", "address")]  # the school's address, and nothing secret
    said = " ".join([way.consent.title, *(words for line in way.consent.told for words in line), way.consent.warning, way.consent.agree, way.consent.waiting])
    for must in ("then close that window", "can't see what you type", "keeps no password", "apart from the browser you use every day", "continue where it left off", "driven by a program",
                 "about every half hour", "Hand anything in", "open one assignment by itself", "records each as you opening the file", "sign in again", "never tries to get past", "rules don't allow",
                 "on this computer and nowhere else"):
        assert must in said, must
    assert way.consent.told[3] == ("What it reads", canvas.READS_WHOLE) == CATALOG["canvas"].way("browser").consent.told[0]  # what is read is the same whichever browser reads


def test_nothing_opens_until_the_user_agrees_and_gives_an_address_noir_can_open(tmp_path):
    mine, world, _, _ = home(tmp_path)
    assert mine.connect("canvas", "own", {"address": "canvas.school.test"}) == {"ok": False, "why": AGREE_FIRST}
    assert mine.connect("canvas", "own", {"address": "", "agreed": True})["ok"] is False
    assert mine.connect("canvas", "own", {"address": "http://canvas.school.test", "agreed": True}) == {"ok": False, "why": canvas.NOT_SECURE.format(host="canvas.school.test")}
    assert world.starts == [] and place(mine)["state"]["connected"] is False and place(mine)["state"]["signing"] is None


def test_connecting_waits_for_the_window_and_keeps_nothing_until_it_is_closed_signed_in(tmp_path):
    mine, world, keys, _ = home(tmp_path)
    seen = {}
    done = connect(mine, world, meanwhile=lambda: seen.update(state=place(mine)["state"], file=(tmp_path / "connections.json").exists(), asked=list(world.canvas.asked)))
    assert {key: value for key, value in done.items() if key != "listing"} == {"ok": True, "waiting": True, "window": True}  # no address is handed to a page: there is a window
    assert seen["state"]["connected"] is False and seen["state"]["signing"] == {"way": "own", "waiting": True, "why": "", "window": True} and seen["file"] is False and seen["asked"] == []
    assert world.starts[1] == ("window", SITE + "/")  # what was typed, tidied: https and the host
    state = place(mine)["state"]
    assert state["connected"] and state["way"] == "own" and state["label"] == "Noir's own browser" and state["signing"] is None and state["shown"] == {"address": "canvas.school.test"}
    assert state["count"] == 3 and state["checked"] == "2026-12-23T09:00:00Z" and state["error"] == "" and state["out"] is False
    assert state["own"]["state"] == "read" and state["own"]["host"] == "canvas.school.test" and "profile" not in json.dumps(state["own"])
    assert sorted(one["title"] for one in mine.listing()["due"]["items"]) == ["Lab report 3", "Problem set 9", "Quiz 6"]
    kept = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    assert kept["connections"]["canvas"]["way"] == "own" and kept["connections"]["canvas"]["values"] == {"address": SITE} and keys.held == {}  # there is no secret of Noir's to keep
    # What a thing asks, and a course whole, are read from what the browser read, as with the helper.
    assert mine.asks(["canvas:assignment:3"])["ok"] is True and mine.course("canvas", "BIO 201")["ok"] is True


def test_a_window_closed_before_signing_in_connects_nothing_and_a_connection_from_before_stays_as_it_was(tmp_path):
    mine, world, keys, _ = home(tmp_path)
    assert mine.connect("canvas", "feed", {"link": LINK})["ok"] is True
    before = place(mine)["state"]
    seen = {}
    connect(mine, world, signed=False, meanwhile=lambda: seen.update(state=place(mine)["state"]))
    assert seen["state"]["connected"] and seen["state"]["way"] == "feed" and seen["state"]["signing"]["waiting"] is True  # as it was, while the window is open
    state = place(mine)["state"]
    assert state["signing"] == {"way": "own", "waiting": False, "why": own.CLOSED_FIRST, "window": True}
    assert {key: value for key, value in state.items() if key != "signing"} == {key: value for key, value in before.items() if key != "signing"} and keys.held == {"canvas:link": LINK}
    mine.stop_connecting("canvas")  # the reason is put away
    assert place(mine)["state"]["signing"] is None


def test_stop_waiting_closes_the_window_and_connects_nothing(tmp_path):
    mine, world, _, _ = home(tmp_path)
    done = mine.connect("canvas", "own", {"address": "canvas.school.test", "agreed": True})
    assert done["waiting"] is True
    until(lambda: world.windows)
    again = mine.connect("canvas", "own", {"address": "canvas.school.test", "agreed": True})  # pressed twice: the window is brought forward, never a second one
    assert again["waiting"] is True and len(world.windows) == 1 and world.fronted == 1
    assert mine.sign_in("canvas")["window"] is True and world.fronted == 2
    mine.stop_connecting("canvas")
    assert world.shuts == 1 and place(mine)["state"]["signing"] is None and place(mine)["state"]["connected"] is False
    settled()
    assert world.canvas.asked == []


def test_a_calendar_link_connected_before_stays_on_underneath_and_a_tick_stays_with_its_assignment(tmp_path):
    mine, world, keys, _ = home(tmp_path)
    assert mine.connect("canvas", "feed", {"link": LINK})["ok"] is True
    assert place(mine)["state"]["site"] == urlsplit(LINK).netloc  # the host of the link, for the form to fill the address in: never the link
    assert LINK not in json.dumps(mine.listing())
    connect(mine, world)
    assert keys.held == {"canvas:link": LINK} and place(mine)["state"]["way"] == "own"
    assert LINK not in json.dumps(mine.listing()) and LINK not in (tmp_path / "connections.json").read_text(encoding="utf-8")


def test_signed_out_later_home_says_so_and_sign_in_again_opens_the_window_with_nothing_agreed_to_twice(tmp_path):
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    since = place(mine)["state"]["since"]
    world.canvas.made["how"] = "signed_out"
    clock[0] = NOW + timedelta(minutes=31)
    assert mine._own.turn() is True
    told = mine.check("canvas")
    state = next(one for one in told["connections"] if one["key"] == "canvas")["state"]
    assert state["out"] is True and state["error"] == OWN_NEEDS["signed_out"].format(name="Canvas") and state["own"]["state"] == "signed_out" and state["count"] == 3  # what was read stays listed
    source = next(one for one in told["due"]["sources"] if one["key"] == "canvas")
    assert source.get("out") is True and source["error"] == state["error"]  # said where what is due is listed, with the way on
    before = len(world.windows)
    again = mine.sign_in("canvas")
    assert {key: value for key, value in again.items() if key != "listing"} == {"ok": True, "waiting": True, "window": True}
    until(lambda: len(world.windows) > before)
    world.canvas.asked.clear()
    world.user_closes(signed=True)
    settled()
    state = place(mine)["state"]
    assert state["out"] is False and state["error"] == "" and state["own"]["state"] == "read" and state["since"] == since and paths(world) == WHOLE
    assert world.set == 1  # the browser's setting was set once, at the first sign-in


def test_turned_away_it_says_so_and_asks_again_only_when_the_user_asks_about_this_place(tmp_path):
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    world.canvas.made["how"] = "person"
    clock[0] = NOW + timedelta(minutes=31)
    mine._own.turn()
    state = place(mine)["state"]
    assert state["stopped"] is True and state["error"] == OWN_NEEDS["stopped"].format(name="Canvas")
    world.canvas.asked.clear()
    mine.check()  # every place read again is nobody asking about this one
    assert mine._own.turn() is False and world.canvas.asked == []
    world.canvas.made.pop("how")
    mine.read_now("canvas")  # the user asks
    assert mine._own.turn() is True and paths(world) == WHOLE and place(mine)["state"]["stopped"] is False


def test_the_files_work_still_to_hand_in_links_to_are_asked_of_noirs_own_browser(tmp_path):
    work = dict(CANVAS["lists"]["1"]["assignment_groups"][0]["assignments"][0], description=f'<p>See <a href="{SITE}/courses/1/files/5/download">the handout</a>.</p>', submission=None)
    lists = {**CANVAS["lists"], "1": {**CANVAS["lists"]["1"], "assignment_groups": [{**CANVAS["lists"]["1"]["assignment_groups"][0], "assignments": [work]}]}}
    world = World({**CANVAS, "lists": lists, "files": {"1/5": {**FILE, "display_name": "Lab 3 handout.txt", "content-type": "text/plain"}}, "stores": {f"{STORE}/files/5/download": "Question 1. Why?\nQuestion 2. How?\n"}})
    mine, world, _, _ = home(tmp_path, world)
    connect(mine, world)
    world.canvas.asked.clear()
    assert mine._own.turn() is True and world.canvas.asked == ["/api/v1/users/self", "/api/v1/courses/1/files/5"] and world.canvas.loaded == [f"{STORE}/files/5/download?token=made-up"]
    asks = mine.check("canvas") and mine.asks(["canvas:assignment:3"])
    assert asks["ok"] and [one["state"] for one in asks["files"]] == ["read"]


def test_disconnecting_forgets_the_browser_whole_and_a_practice_run_starts_none(tmp_path):
    mine, world, _, _ = home(tmp_path)
    connect(mine, world)
    assert (tmp_path / "own" / "profiles").is_dir()
    mine.disconnect("canvas")
    assert not (tmp_path / "own").exists() and place(mine)["state"]["connected"] is False
    # A practice run: a made-up browser, signed in at once, with the place's own made-up courses.
    practice = Connections(practice=True)
    done = practice.connect("canvas", "own", {"address": "canvas.practice.example", "agreed": True})
    assert done["ok"] and "waiting" not in done and isinstance(practice._own, PracticeOwn)
    state = next(one for one in done["listing"]["connections"] if one["key"] == "canvas")["state"]
    assert state["way"] == "own" and state["own"]["state"] == "read" and state["count"] == 9


def test_while_the_sign_in_is_checked_the_card_is_told_so(tmp_path):
    mine, world, _, _ = home(tmp_path)
    told, seen = [], []
    mine.hear(told.append)
    world.canvas.on_ask = lambda path: seen.append(place(mine)["state"]["signing"]) if not seen else None
    connect(mine, world)
    # The window is closed and the site is being asked who is there: said in the browser's words, with nothing to press.
    assert seen == [{"way": "own", "waiting": True, "why": "", "window": True, "says": own.STATES["checking"]}]
    assert any(next(one for one in listing["connections"] if one["key"] == "canvas")["state"]["signing"] == seen[0] for listing in told)  # and the window was told, with nobody asking
    assert place(mine)["state"]["signing"] is None and next(one for one in told[-1]["connections"] if one["key"] == "canvas")["state"]["connected"]


def test_asking_about_the_place_has_noirs_browser_read_it_and_nobody_asking_does_not(tmp_path):
    mine, world, _, _ = home(tmp_path)
    connect(mine, world)
    world.canvas.asked.clear()
    mine.check()
    mine.check("canvas")
    assert mine._own.turn() is False and world.canvas.asked == []  # read again on a timer, or for every place: nobody asked about this one
    mine.check("canvas", asked=True)  # Check now, where what is due is listed
    assert mine._own.turn() is True and paths(world) == WHOLE


def test_a_kept_links_host_is_the_link_now_kept(tmp_path):
    other = "https://canvas.other.test/feeds/calendars/user_made-up-other.ics"
    mine, world, keys, _ = home(tmp_path, get=lambda address, **more: feed_get()(LINK, **more))
    assert mine.connect("canvas", "feed", {"link": LINK})["ok"] and place(mine)["state"]["site"] == urlsplit(LINK).netloc
    assert mine.connect("canvas", "feed", {"link": other})["ok"]  # changed in the same second
    assert place(mine)["state"]["site"] == "canvas.other.test" and other not in json.dumps(mine.listing())
    mine.disconnect("canvas")
    assert place(mine)["state"]["site"] == ""


class Watched:
    """A stand-in for Noir's own browser, for what the connections do with it while a window is open."""

    practice = False

    def __init__(self):
        self.started = self.stopped = 0
        self.mark = 0

    def start(self):
        self.started += 1

    def stop(self):
        self.stopped += 1

    def cancel(self):
        pass

    def changed(self):
        return (self.mark,)

    def status(self):
        return {"here": True, "browser": "Chrome", "site": SITE, "host": "canvas.school.test", "state": "read", "says": "Read", "at": "", "why": "", "every": own.EVERY_SECONDS}

    def handed(self, kind):
        return None, {}

    def want(self, read=False, files=()):
        pass


def test_a_window_open_starts_noirs_browser_reading_and_noir_closing_stops_it(tmp_path, monkeypatch):
    import concierge.connections as connections

    monkeypatch.setattr(connections, "HELPER_LOOK_SECONDS", 0.02)
    watched = Watched()
    mine = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=feed_get(), now=lambda: NOW, own=watched)
    assert watched.started == 0  # nothing reads with no window open
    told = []
    thread = mine.watch(told.append, every=3600)
    try:
        assert watched.started == 1
    finally:
        mine.stop()
        thread.join(5)
    assert watched.stopped == 1


def test_what_noirs_browser_read_is_picked_up_by_itself_while_a_window_is_open(tmp_path, monkeypatch):
    import concierge.connections as connections

    monkeypatch.setattr(connections, "HELPER_LOOK_SECONDS", 0.02)
    mine, world, _, clock = home(tmp_path)
    connect(mine, world)
    told = []
    thread = mine.watch(told.append, every=3600)
    try:
        time.sleep(0.2)  # looked at a few times with nothing changed
        said = len(told)
        world.canvas.made["how"] = "signed_out"
        clock[0] = NOW + timedelta(minutes=31)
        mine._own.turn()  # the half hour's reading, here or by the browser's own looking, finds the sign-in gone
        until(lambda: len(told) > said)
        state = next(one for one in told[-1]["connections"] if one["key"] == "canvas")["state"]
        assert state["out"] is True and state["own"]["state"] == "signed_out"  # the window is told, with nobody pressing anything
    finally:
        mine.stop()
        thread.join(5)


# ------------------------------------------------------------ what they typed there, by a yes of its own (25 December 2026)

TYPES = PLAYS["typed"]["canvas"]


def test_a_new_yes_covers_what_they_typed_and_a_sign_in_that_comes_to_nothing_takes_it_back(tmp_path):
    mine, world, _, _ = home(tmp_path, World(TYPES))
    assert mine._own.typed is False and mine.typed() == []
    connect(mine, world, signed=False)
    assert mine._own.typed is False  # nobody signed in: what the sheet said covers nothing
    connect(mine, world)
    assert mine._own.typed is True and "grew" not in place(mine)["state"]
    said = mine.typed()
    assert [(one["title"], one["course"], one["place"]) for one in said] == [("Reading response 1", "BIO 201", "Canvas"), ("Discussion 3", "BIO 201", "Canvas"), ("Essay 1", "BIO 201", "Canvas")]
    assert said[0]["id"] == "canvas:assignment:3" and said[0]["text"] == "I don't buy it." and said[0]["asks"] == "What Reading response 1 asks."
    assert "I don't buy it" not in json.dumps(mine.listing())  # a page is told of it only where it is asked for
    again = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=feed_get(), now=lambda: NOW, own=browser(tmp_path, world))
    assert again._own.typed is True and len(again.typed()) == 3  # opened again, the yes stands
    mine.disconnect("canvas")
    assert mine._own.typed is False and mine.typed() == []


def test_a_place_agreed_to_before_goes_on_as_it_was_until_its_own_button_is_pressed(tmp_path):
    mine, world, _, clock = home(tmp_path, World(TYPES))
    connect(mine, world)
    kept = json.loads((tmp_path / "connections.json").read_text(encoding="utf-8"))
    assert kept["connections"]["canvas"].pop("terms_agreed") == 2  # as it was agreed to on 23 December, with no word on typed text
    (tmp_path / "connections.json").write_text(json.dumps(kept), encoding="utf-8")
    mine = Connections(path=tmp_path / "connections.json", keys=MemoryKeys(), get=feed_get(), now=lambda: clock[0], own=browser(tmp_path, world))
    assert mine._own.typed is False and mine.typed() == []  # even what a reading holds already is not handed on
    offered = place(mine)["state"]["grew"]
    assert offered["quiet"] is True and offered["go"] == "List them" and "typed at Canvas" in offered["says"]
    assert mine.agree("canvas")["ok"] is True
    assert mine._own.typed is True and "grew" not in place(mine)["state"] and mine._own._asked is True and len(mine.typed()) == 3
    assert mine.agree("canvas") == {"ok": False, "why": NOTHING_TO_AGREE}


def test_the_sign_in_opened_again_with_nothing_agreed_to_covers_no_more_than_before(tmp_path):
    mine, world, _, _ = home(tmp_path, World(TYPES))
    connect(mine, world)
    mine._state["canvas"]["terms_agreed"] = 1
    mine._let_typed()
    before = len(world.windows)
    assert mine.sign_in("canvas")["ok"]
    until(lambda: len(world.windows) > before)
    assert mine._own.typed is False
    world.user_closes(True)
    settled()
    assert mine._own.typed is False and place(mine)["state"]["grew"]["go"] == "List them"
    connect(mine, world)  # through its sheet, which says it
    assert mine._own.typed is True and "grew" not in place(mine)["state"]


# ------------------------------------------------------------ one course looked at again, after its hand-in page was opened (25 December 2026)


def test_one_course_is_looked_at_again_as_the_helper_does_it(played):
    site, heard = Canvas(CANVAS), []
    how, me = own.signed_in(site.answer, SITE, lambda: None)
    assert own.one_look(site.answer, SITE, "1", me, heard.append, lambda: None) == ("read", "") and how == "ok"
    theirs = played["looks again"]
    assert site.asked == [row["url"].replace(SITE, "") for row in before_a_mark(theirs["asked"])]
    assert heard == [row for row in before_a_mark(theirs["toNoir"]) if row.get("type") == "look"]
    for lists, ends in (({"1": {"assignment_groups": "signed_out"}}, "signed_out"), ({"1": {"assignment_groups": "person"}}, "stopped"), ({"1": {"assignment_groups": "refused"}}, "read")):
        said = []
        assert own.one_look(Canvas({**CANVAS, "lists": lists}).answer, SITE, "1", "77", said.append, lambda: None)[0] == ends and said == []  # a list the site won't give hands nothing over: what was kept stays


def test_a_look_starts_the_browser_for_one_course_and_is_no_reading(tmp_path):
    clock = [NOW]
    world = World(CANVAS)
    mine = browser(tmp_path, world, clock)
    sign_in(mine, world)
    before, stands = mine.handed("canvas")[0], mine.status()
    world.canvas.asked.clear()
    clock[0] = NOW + timedelta(minutes=5)
    mine.look(SITE, "1/../2")
    mine.look("https://other.school.test", "1")
    assert mine.turn() is False and world.canvas.asked == []  # no course's number, and no site of the user's
    mine.look(SITE, "2")
    mine.look(SITE, "2")
    assert mine.turn() is True and paths(world) == ["/api/v1/users/self", "/api/v1/courses/2/assignment_groups"]
    after = mine.handed("canvas")[0]
    assert after["read"] == before["read"] and mine.status()["at"] == stands["at"] and [one["read"] > before["read"] for one in after["courses"]] == [False, True]
    assert mine.turn() is False  # done once
    world.canvas.asked.clear()
    mine.look(SITE, "1")
    mine.want(read=True)
    assert mine.turn() is True and paths(world).count("/api/v1/courses/1/assignment_groups") == 1  # a whole reading has it already
    world.canvas.made["how"] = "signed_out"
    mine.look(SITE, "1")
    assert mine.turn() is True and mine.status()["state"] == "signed_out"
    world.canvas.asked.clear()
    mine.look(SITE, "1")
    assert mine.turn() is False and world.canvas.asked == []  # signed out, nothing more is asked by itself
