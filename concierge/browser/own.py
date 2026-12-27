"""A browser of Noir's own, signed in to by the user once (23 December 2026).

The helper in the user's everyday browser (`extension/`) needs the user to load it by hand, and reads only while
that browser is open. The user asked whether Noir could not open a browser itself and check everything. It can't
drive their everyday browser: a browser refuses to be driven on its usual profile, and an extension can't be added
to it without the user. So Noir runs its own copy of Chrome or Edge, with a profile that belongs to Noir and sits
in Noir's own folder, apart from the browser the user uses every day.

Two different starts of that browser, never mixed:

- **The sign-in window** is an ordinary window with no line into it at all. It opens on the school's own page,
  the user signs in there as they always do (their school's sign-in, a push to their phone), and closes the
  window. Noir can't see what is typed in it, and keeps no password. Because nothing drives it, it is a plain
  browser to the school's sign-in, which refuses one that is driven.
- **A reading** starts the same browser again with no window, driven by its debugging pipe (two handles only
  this process and that browser hold: no port is opened that another program could knock on). It asks the site
  for the same few lists the helper asks for, one at a time, and is closed again. It says what it is (a browser
  with no window, driven by a program) and never hides it.

What a probe on throwaway profiles found, which this is built on (`evals/school/own-browser/probe.md`): a sign-in
with no date on it (which is what a course site gives) is not written down by the browser at all, so it is gone
when the window closes, unless the browser is set to "continue where you left off". Hand-writing that setting,
or a start-up switch, did not do it; setting it on the browser's own settings page did. So before the first
sign-in Noir sets that one setting there, once (`_prepare`). And a browser that continues where it left off opens
its last tabs again, so the tabs it had are forgotten before every start (`forget_tabs`): the driven browser
never loads a page the user had open, and never a sign-in page. Where a browser keeps its tabs is its own affair
and has changed once already (26 December 2026: a second folder, switched on from Google's side, which Noir did
not clear, so every reading left a window behind and the next sign-in opened them all). So the driven browser also
closes every page but Noir's own before it ends (`Driven.close`): wherever the tabs are kept, they can't pile up.

What the driven browser may be told is fixed here (`MAY_SEND`), and so is every address and every script: it
opens one of the site's own list addresses or its own settings page, runs one of three scripts written below,
and loads a file from where the site says it is. It is never asked for a cookie, never told to type or click,
and takes no picture. Signed out, it asks one question and stops: only the user signs in, in the window.

The sign-in stays where the browser keeps it, in that profile, protected the way the browser protects any
sign-in. Noir never reads it out, so it is not in the password store as Noir's other secrets are; removing the
connection deletes the profile.

What was read is kept exactly as the helper's is (`host.Host`, in a folder of its own), so everything that reads
a course site whole (`connections/canvas_whole.py`) works on it unchanged.
"""

from __future__ import annotations

import base64
import json
import math
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from . import MAX_WANTED, Helper, MemoryRegistry, _stamp, _utc
from .host import A_SITE, Host, read_json, site_dir, write_whole

FOLDER = "own"  # in the data folder: the profiles, and what was read
KEPT = "own.json"  # which site, which browser, and which browsers were set to keep a sign-in
VERSION = "own 6"  # who read, said with each reading
KIND = "canvas"
EVERY_SECONDS = 30 * 60  # a full look about every half hour, while Noir is open
SLOW_SECONDS = 60 * 60  # after a site asks for fewer requests
TURN_SECONDS = 20  # how often it is looked at whether anything is to do
PAUSE_SECONDS = 0.4  # between two requests: one at a time, never a burst
NAP_SECONDS = 0.2  # between two looks at whether a page has loaded
LOAD_SECONDS = 20  # how long a page may take to load
ANSWER_SECONDS = 45  # how long the browser may take over one thing it was told
END_SECONDS = 10  # how long it may take to close
FORGET_TRIES = 20  # how often its folder is tried again while the browser lets go of it
PER_PAGE = 50
MOST_PAGES = 10
MOST_COURSES = 20  # read whole at one reading
MOST_PAST = 80  # courses of terms that are over, handed on by name, term and grade only
MOST_FILE_BYTES = 20 * 1024 * 1024
MOST_TEXT = 400 * 1000  # one page's own words, as markup
MOST_TYPED = 40 * 1000  # of one answer or post the user typed there, as markup
MOST_POSTS = 6  # of their posts in one discussion
MOST_ANSWER = 12 * 1000 * 1000  # one list's page, as text
MOST_TABS = 60  # the lines of a course's own menu
MOST_WIKI = 40  # a course's own pages handed on with their words
MOST_WIKI_TEXT = 300 * 1000  # of all of a course's pages together
WIKI_TEXT = 60 * 1000  # of one of them
LATELY_MS = 45 * 24 * 60 * 60 * 1000  # how long after a course ends it is still read whole: its last grades are posted then
CHUNK = 512 * 1024
GUARD = re.compile(r"^\s*while\(1\);")  # Canvas puts this in front of what it answers a signed-in browser
JSON_START = re.compile(r"^\s*(?:while\(1\);)?\s*[\[{]")
A_NUMBER = re.compile(r"\d{1,24}")
PERSON_CHECK = re.compile(r"captcha|are you a (?:human|robot)|verify (?:that )?you(?:'| a)re (?:a )?human|unusual traffic|cf-challenge|challenge-platform", re.I)
SLOWED = re.compile(r"rate limit exceeded", re.I)
NEXT = re.compile(r'<([^>]+)>\s*;\s*rel="next"')
# Where Canvas keeps the files of its courses: a file is loaded only from the site itself or from one of these.
FILE_STORES = (".inscloudgate.net", ".canvas-user-content.com")
# The site's own list addresses, the only ones ever asked: the same as the helper's (extension/background.js).
LISTS = {
    "self": lambda: "/api/v1/users/self",
    "courses": lambda: f"/api/v1/courses?enrollment_state=active&include[]=term&include[]=total_scores&include[]=syllabus_body&per_page={PER_PAGE}",
    "finished": lambda: f"/api/v1/courses?enrollment_state=completed&include[]=term&include[]=total_scores&include[]=syllabus_body&per_page={PER_PAGE}",
    "groups": lambda course: f"/api/v1/courses/{course}/assignment_groups?include[]=assignments&include[]=submission&per_page={PER_PAGE}",
    "modules": lambda course: f"/api/v1/courses/{course}/modules?include[]=items&per_page={PER_PAGE}",
    "tabs": lambda course: f"/api/v1/courses/{course}/tabs?per_page={PER_PAGE}",
    "pages": lambda course: f"/api/v1/courses/{course}/pages?include[]=body&per_page={PER_PAGE}",
    "file": lambda course, file: f"/api/v1/courses/{course}/files/{file}",
}
CLIMBS = re.compile(r"/(?:\.|%2e){1,2}(?:/|$)|\\", re.I)
STOPS = ("signed_out", "stopped", "slow", "unreached")  # what ends a reading where it is

# Everything the driven browser is ever told. Nothing that reads a cookie, types, clicks or takes a picture.
MAY_SEND = frozenset({"Target.createTarget", "Target.attachToTarget", "Target.getTargets", "Target.closeTarget", "Runtime.evaluate", "Page.getFrameTree",
                      "Network.loadNetworkResource", "IO.read", "IO.close", "Browser.close"})
# The three scripts it ever runs, each with at most one value put after it. `ASK` is one GET of one of the site's
# own list addresses from a page of that site: an answer that points somewhere else (the sign-in) is not followed.
ASK = """(async (path) => {
  const stop = new AbortController();
  const timer = setTimeout(() => stop.abort(), 30000);
  try {
    const answer = await fetch(path, { method: "GET", credentials: "include", redirect: "manual", cache: "no-store", headers: { Accept: "application/json+canvas-string-ids, application/json" }, signal: stop.signal });
    const body = await answer.text();
    return JSON.stringify({ status: answer.status, type: answer.type, link: answer.headers.get("Link") || "", body: body.length > %d ? "" : body, long: body.length > %d });
  } catch (error) { return JSON.stringify({ error: true }); } finally { clearTimeout(timer); }
})""" % (MOST_ANSWER, MOST_ANSWER)
WHERE = """(() => JSON.stringify([document.readyState, location.origin]))"""
# The browser's own setting "continue where you left off", set on its own settings page: with it a sign-in that has
# no date on it is kept when the window closes. Nothing else of the browser is set.
KEEP_SIGN_IN = """(() => new Promise((done) => { try { chrome.settingsPrivate.setPref("session.restore_on_startup", 1, "", (ok) => chrome.settingsPrivate.getPref("session.restore_on_startup", (now) => done(JSON.stringify({ ok: ok === true, now: now ? now.value : null })))); } catch (error) { done(JSON.stringify({ ok: false })); } }))"""
SCRIPTS = (ASK, WHERE, KEEP_SIGN_IN)
# Each browser Noir can run: its name, where it is installed, and its own settings page.
BROWSERS = (("Chrome", ("Google", "Chrome", "Application", "chrome.exe"), "chrome://settings/onStartup"),
            ("Edge", ("Microsoft", "Edge", "Application", "msedge.exe"), "edge://settings/startHomeNTP"))
SETTINGS = {name: page for name, _, page in BROWSERS}
# How each start is made. The sign-in window is a plain window: nothing here drives it.
QUIET = ("--no-first-run", "--no-default-browser-check", "--disable-background-mode", "--disable-search-engine-choice-screen")
NO_WINDOW = ("--headless=new", "--disable-sync", "--disable-component-update", "--disable-background-networking")

NOT_HERE_YET = "Noir's own browser works on Windows for now."
NO_BROWSER = "Noir found neither Chrome nor Edge on this computer, and it needs one of them to read with."
NOT_A_SITE = "That is not an address Noir can open."
NOT_STARTED = "Noir couldn't start its browser, so nothing was kept."
NOT_KEPT = "Noir couldn't set its browser to keep a sign-in once its window is closed, so a sign-in there wouldn't last. Nothing was kept."
ALREADY_SIGNING = "The sign-in window is open already."
GIVEN_UP = "It is being forgotten."
NOT_WRITTEN = "The site answered, but what it said couldn't be kept on this computer. Your disk may be full."
CLOSED_FIRST = "The window was closed before the sign-in was finished, so nothing was kept. Open it again, sign in, and close it once your courses show."
MOVED = "That address leads to {host}. Connect with that address instead."
PERSON = "It asked to prove a person is there."
ELSEWHERE = "The file is kept somewhere Noir's browser isn't let read. Open it in your browser and attach it in Noir instead."
# How the site stands, in words a card shows.
STATES = {"none": "Not signed in yet", "signing": "Waiting for you to sign in and close the window", "checking": "Checking the sign-in", "reading": "Reading now", "read": "Read",
          "signed_out": "Needs your sign-in", "stopped": "The site turned Noir's browser away. Nothing more is asked until you press Read now",
          "slow": "The site asked for fewer requests. Noir waits an hour before it reads again", "unreached": "The site couldn't be reached",
          "not_it": "That address didn't answer the way the site should", "moved": "That address leads to another site",
          "no_browser": "Neither Chrome nor Edge was found", "not_here": "Windows for now"}
# Why a sign-in came to nothing, by how the first reading after it went.
WHY_NOT = {"signed_out": CLOSED_FIRST, "stopped": "The site turned Noir's browser away, so nothing was kept. " + PERSON,
           "slow": "The site asked for fewer requests just then, so nothing was kept. Try again in an hour.",
           "unreached": "The site couldn't be reached from Noir's browser, so nothing was kept.",
           "not_it": "That address didn't answer the way the site should, so nothing was kept. Check the address."}


class Trouble(Exception):
    """The browser couldn't be started, or didn't answer."""


# ---------------------------------------------------------------- the browser itself


def _installed(env=None) -> list[tuple[str, str]]:
    env = os.environ if env is None else env
    found = []
    for name, parts, _ in BROWSERS:
        for root in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            path = Path(env[root], *parts) if env.get(root) else None
            if path and path.is_file():
                found.append((name, str(path)))
                break
    return found


def window_args(exe: str, profile: Path, address: str, switches=()) -> list[str]:
    """How the sign-in window is started: an ordinary window on one address. Nothing here lets anything drive it."""
    return [exe, f"--user-data-dir={profile}", *QUIET, *switches, "--new-window", address]


def driven_args(exe: str, profile: Path, handles: tuple[int, int], switches=()) -> list[str]:
    """How a reading is started: no window, and driven by a pipe of two handles, never by a port another program could reach."""
    return [exe, f"--user-data-dir={profile}", "--remote-debugging-pipe", f"--remote-debugging-io-pipes={handles[0]},{handles[1]}", *QUIET, *NO_WINDOW, *switches, "about:blank"]


def forget_tabs(profile: Path) -> None:
    """The tabs the browser had open are never opened again: set to continue where it left off, it would load them
    by itself at the next start, with no window, and one of them may be the sign-in page. It keeps them in every
    folder whose name begins with "Sessions" (`Sessions`, and since December 2026 `Sessions_Encrypted` beside it);
    the sign-in is not in them."""
    for turn in range(5):
        kept = [one for one in (Path(profile) / "Default").glob("Sessions*") if one.is_dir()]
        if not kept:
            return
        if turn:
            time.sleep(0.2)  # the browser lets go of its files a moment after it ends
        for one in kept:
            shutil.rmtree(one, ignore_errors=True)


def _windows_of(pid: int) -> list:
    """The windows of one program Noir started."""
    if sys.platform != "win32":
        return []
    import ctypes
    from ctypes import wintypes

    user, found = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(window, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid and user.IsWindowVisible(window):
            found.append(window)
        return True

    user.EnumWindows(each, 0)
    return found


class Pipe:
    """A browser with no window, driven by its debugging pipe: two handles that only this process and that browser
    hold. No port is opened. One thing is told at a time and its answer waited for."""

    def __init__(self, exe: str, profile: Path, switches=()):
        if sys.platform != "win32":
            raise Trouble(NOT_HERE_YET)
        import msvcrt

        to_read, to_write = os.pipe()
        from_read, from_write = os.pipe()
        theirs_in, theirs_out = msvcrt.get_osfhandle(to_read), msvcrt.get_osfhandle(from_write)
        os.set_handle_inheritable(theirs_in, True)
        os.set_handle_inheritable(theirs_out, True)
        startup = subprocess.STARTUPINFO()
        startup.lpAttributeList = {"handle_list": [theirs_in, theirs_out]}  # the browser is handed these two and nothing else
        try:
            self.proc = subprocess.Popen(driven_args(exe, profile, (theirs_in, theirs_out), switches), startupinfo=startup, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as error:
            for one in (to_read, to_write, from_read, from_write):
                os.close(one)
            raise Trouble(NOT_STARTED) from error
        os.close(to_read)
        os.close(from_write)
        self._out, self._in = os.fdopen(to_write, "wb", buffering=0), os.fdopen(from_read, "rb", buffering=0)
        self._answers: queue.Queue = queue.Queue()
        self._next = 1
        threading.Thread(target=self._listen, name="noir-own-browser", daemon=True).start()

    def _listen(self) -> None:
        held = b""
        try:
            while True:
                piece = self._in.read(65536)
                if not piece:
                    break
                held += piece
                while b"\0" in held:
                    one, held = held.split(b"\0", 1)
                    try:
                        said = json.loads(one)
                    except ValueError:
                        continue
                    if isinstance(said, dict) and "id" in said:  # what it says with nobody asking is not listened to
                        self._answers.put(said)
        except (OSError, ValueError):
            pass
        self._answers.put(None)

    def send(self, method: str, params: dict | None = None, session: str = "", seconds: float = ANSWER_SECONDS) -> dict:
        mine, self._next = self._next, self._next + 1
        told = {"id": mine, "method": method, "params": params or {}, **({"sessionId": session} if session else {})}
        try:
            self._out.write(json.dumps(told).encode("utf-8") + b"\0")
        except (OSError, ValueError) as error:
            raise Trouble(NOT_STARTED) from error
        until = time.monotonic() + seconds
        while True:
            try:
                said = self._answers.get(timeout=max(0.05, until - time.monotonic()))
            except queue.Empty:
                raise Trouble(NOT_STARTED) from None
            if said is None:
                self._answers.put(None)
                raise Trouble(NOT_STARTED)
            if said.get("id") == mine:
                if "error" in said:
                    raise Trouble(NOT_STARTED)
                return said.get("result") if isinstance(said.get("result"), dict) else {}

    def kill(self) -> None:
        """Ended at once: a program Noir started, and only that one. What waits for its answer is told there is none."""
        self.proc.kill()

    def close(self) -> None:
        try:
            self.send("Browser.close", seconds=5)
        except Trouble:
            pass
        try:
            self.proc.wait(END_SECONDS)
        except subprocess.TimeoutExpired:
            self.proc.kill()  # a program Noir started, and only that one
        for one in (self._out, self._in):
            try:
                one.close()
            except OSError:
                pass


class Chromium:
    """What finds and starts the browser. A test, and a play against a made-up school, hand `OwnBrowser` another."""

    def __init__(self, switches=(), env=None):
        self.switches = tuple(switches)  # more switches for every start: only a play's, to reach its made-up school
        self._env = env

    def find(self, name: str = "") -> tuple[str, str] | None:
        """A browser that is installed: the one of that name, or the first there is."""
        return next((one for one in _installed(self._env) if not name or one[0] == name), None)

    def window(self, exe: str, profile: Path, address: str):
        """An ordinary window on one address, with nothing driving it. Waiting for it ends when the user closes it."""
        return subprocess.Popen(window_args(exe, profile, address, self.switches), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def driven(self, exe: str, profile: Path) -> Pipe:
        return Pipe(exe, profile, self.switches)

    def front(self, proc) -> None:
        if sys.platform != "win32":
            return
        import ctypes

        for window in _windows_of(proc.pid):
            ctypes.windll.user32.ShowWindow(window, 9)  # as it was before it was minimized
            ctypes.windll.user32.SetForegroundWindow(window)

    def shut(self, proc) -> None:
        """Close the sign-in window as a person would; a browser that stays is ended. Only the one Noir started."""
        if sys.platform == "win32":
            import ctypes

            for window in _windows_of(proc.pid):
                ctypes.windll.user32.PostMessageW(window, 0x0010, 0, 0)
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            proc.kill()


class Tab:
    def __init__(self, driven: "Driven", session: str, origin: str):
        self._driven, self._session, self.origin = driven, session, origin

    def run(self, script: str, *value) -> str:
        """One of the three scripts, with at most one value after it. What it hands back, as text."""
        if not any(script is one for one in SCRIPTS):
            raise Trouble(NOT_STARTED)
        said = self._driven.send("Runtime.evaluate", {"expression": f"{script}({json.dumps(value[0]) if value else ''})", "awaitPromise": True, "returnByValue": True}, self._session)
        result = said.get("result") if isinstance(said.get("result"), dict) else {}
        return result.get("value") if isinstance(result.get("value"), str) and not said.get("exceptionDetails") else ""

    def fetch(self, path: str) -> dict:
        """One GET of one of the site's own list addresses, asked from a page of that site."""
        if not path.startswith("/api/v1/"):
            return {"error": True}
        try:
            got = json.loads(self.run(ASK, path) or "null")
        except ValueError:
            got = None
        return got if isinstance(got, dict) else {"error": True}

    def load(self, address: str) -> bytes | None:
        """A file from where the site says it is: the site itself or where it keeps its files, and only https."""
        frame = self._driven.send("Page.getFrameTree", {}, self._session).get("frameTree", {}).get("frame", {}).get("id", "")
        got = self._driven.send("Network.loadNetworkResource", {"frameId": frame, "url": address, "options": {"disableCache": True, "includeCredentials": True}}, self._session).get("resource", {})
        stream = got.get("stream") if isinstance(got, dict) else None
        whole, fine = b"", isinstance(got, dict) and got.get("success") is True and got.get("httpStatusCode") == 200
        if stream:
            try:
                while fine:
                    part = self._driven.send("IO.read", {"handle": stream, "size": CHUNK}, self._session)
                    data = part.get("data") if isinstance(part.get("data"), str) else ""
                    whole += base64.b64decode(data) if part.get("base64Encoded") else data.encode("utf-8")
                    if part.get("eof") or len(whole) > MOST_FILE_BYTES or not data:
                        break
            finally:
                self._driven.send("IO.close", {"handle": stream}, self._session)
        return whole if fine else None


class Driven:
    """The browser with no window, and the little it is ever told. `line` is what carries it: the pipe, or a test's."""

    def __init__(self, line, nap=None, clock=None):
        self._line = line
        self._nap = nap or (lambda: time.sleep(NAP_SECONDS))
        self._clock = clock or time.monotonic
        self._mine = ""  # the page Noir opened last

    def send(self, method: str, params: dict | None = None, session: str = "") -> dict:
        if method not in MAY_SEND:  # whatever asks: nothing but these is ever told to the browser
            raise Trouble(NOT_STARTED)
        said = self._line.send(method, params or {}, session)
        return said if isinstance(said, dict) else {}

    def _open(self, address: str) -> Tab:
        target = self._mine = self.send("Target.createTarget", {"url": address}).get("targetId", "")
        tab = Tab(self, self.send("Target.attachToTarget", {"targetId": target, "flatten": True}).get("sessionId", ""), "")
        until = self._clock() + LOAD_SECONDS
        while True:
            try:
                ready, origin = json.loads(tab.run(WHERE) or "[]")
            except (ValueError, TypeError):
                ready, origin = "", ""
            if ready == "complete" and origin not in ("", "null"):
                tab.origin = origin
                return tab
            if self._clock() > until:
                raise Trouble(NOT_STARTED)
            self._nap()

    def at_site(self, site: str) -> Tab:
        """A page of the site, on one of its own list addresses: what is asked next is asked of that site and no other."""
        if not A_SITE.match(site):
            raise Trouble(NOT_A_SITE)
        return self._open(site + LISTS["self"]())

    def at_settings(self, browser: str) -> Tab:
        return self._open(SETTINGS[browser])

    def _only_mine(self) -> None:
        """Close every page but Noir's own. There should be none but the blank one it starts on: any other was opened by
        the browser itself, from tabs `forget_tabs` did not find, and left open it would be there again at the next start."""
        for one in self.send("Target.getTargets").get("targetInfos") or []:
            if isinstance(one, dict) and one.get("type") == "page" and one.get("targetId") and one["targetId"] != self._mine:
                self.send("Target.closeTarget", {"targetId": one["targetId"]})

    def cut(self) -> None:
        """End the browser now, whatever it is in the middle of."""
        self._line.kill()

    def close(self) -> None:
        try:
            if self._mine:
                self._only_mine()
        except Trouble:
            pass  # a browser that no longer answers is ended all the same
        finally:
            self._line.close()


# ---------------------------------------------------------------- asking a site: the helper's reading, word for word


def _text(value, most: int = 300) -> str:
    return value[:most] if isinstance(value, str) else ""


def _number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def _ident(value) -> str:
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value) if isinstance(value, (str, int)) and not isinstance(value, bool) else ""
    return text if A_NUMBER.fullmatch(text) else ""


def following(origin: str, header: str) -> str:
    """The next page of a list, only when the site names one of its own list addresses for it."""
    found = NEXT.search(header or "")
    if not found:
        return ""
    try:
        there, here = urlsplit(urljoin(origin, found.group(1))), urlsplit(origin)
    except ValueError:
        return ""
    if (there.scheme, there.netloc) != (here.scheme, here.netloc) or not there.path.startswith("/api/v1/") or CLIMBS.search(there.path):
        return ""  # (a browser follows ".." itself: "/api/v1/../../logout" is asked for as "/logout")
    return there.path + (f"?{there.query}" if there.query else "")


def ask(fetch, origin: str, path: str, pause) -> dict:
    """One GET of one of the site's own list addresses. Says how it went in a word, and hands over what came."""
    pause()
    got = fetch(path)
    if not isinstance(got, dict) or got.get("error"):
        return {"how": "unreached"}
    status, body = got.get("status"), got.get("body") if isinstance(got.get("body"), str) else ""
    if not isinstance(status, int) or isinstance(status, bool):
        return {"how": "not_it"}
    if got.get("type") == "opaqueredirect" or status == 401 or 300 <= status < 400:
        return {"how": "signed_out"}
    if status == 429 or (status == 403 and SLOWED.search(body)):
        return {"how": "slow"}
    if PERSON_CHECK.search(body[:20000]) and not JSON_START.match(body):
        return {"how": "stopped", "why": PERSON}
    if status == 403:
        return {"how": "refused"}
    if status == 404:
        return {"how": "gone"}
    if status != 200 or got.get("long"):
        return {"how": "unreached" if status >= 500 else "not_it"}
    try:
        data = json.loads(GUARD.sub("", body, count=1))
    except ValueError:
        return {"how": "not_it"}
    if not isinstance(data, (dict, list)):
        return {"how": "not_it"}
    return {"how": "ok", "data": data, "next": following(origin, got.get("link") if isinstance(got.get("link"), str) else "")}


def listed(fetch, origin: str, path: str, pause, most: int = MOST_PAGES) -> dict:
    """A whole list, page by page."""
    rows, following_page = [], path
    for _ in range(most):
        if not following_page:
            break
        got = ask(fetch, origin, following_page, pause)
        if got["how"] != "ok":
            return {"how": got["how"], "why": got.get("why", ""), "rows": rows}
        if not isinstance(got["data"], list):
            return {"how": "not_it", "why": "", "rows": rows}
        rows.extend(got["data"])
        following_page = got["next"]
    return {"how": "ok", "why": "", "rows": rows, "more": bool(following_page)}


def _typed(handed: dict) -> list[str]:
    """What the user typed there as this piece of work: their answer in the site's own box, or their own posts in its discussion. The list
    of assignments carries both already, so nothing more is asked of the site. Never a quiz's answers, and never a post of anyone else's."""
    if handed.get("submission_type") == "online_text_entry":
        return [one for one in [_text(handed.get("body"), MOST_TYPED)] if one.strip()]
    mine = _ident(handed.get("user_id"))
    if handed.get("submission_type") != "discussion_topic" or not mine or not isinstance(handed.get("discussion_entries"), list):
        return []
    posts = [one for one in handed["discussion_entries"] if isinstance(one, dict) and _ident(one.get("user_id")) == mine][:MOST_POSTS]
    return [one for one in (_text(post.get("message"), MOST_TYPED) for post in posts) if one.strip()]


def _work(row: dict, typed: bool = False) -> dict:
    # `typed`: the user agreed to that too. Without it, what they typed is dropped here as it always was.
    handed = row.get("submission") if isinstance(row.get("submission"), dict) else None
    types = [_text(one, 40) for one in row["submission_types"]][:10] if isinstance(row.get("submission_types"), list) else []
    tool = _text(row["external_tool_tag_attributes"].get("url"), 500) if isinstance(row.get("external_tool_tag_attributes"), dict) else ""
    return {
        "id": _ident(row.get("id")), "name": _text(row.get("name")), "description": _text(row.get("description"), MOST_TEXT), "due_at": _text(row.get("due_at"), 40), "points_possible": _number(row.get("points_possible")),
        "submission_types": types, "html_url": _text(row.get("html_url"), 500), "allowed_attempts": _number(row.get("allowed_attempts")), "locked_for_user": row.get("locked_for_user") is True,
        "lock_explanation": _text(row.get("lock_explanation"), 1000), "quiz": row.get("is_quiz_assignment") is True or "online_quiz" in types, "tool": tool,
        "rubric": [{"description": _text(one.get("description") if isinstance(one, dict) else None), "points": _number(one.get("points") if isinstance(one, dict) else None)} for one in row["rubric"][:30]] if isinstance(row.get("rubric"), list) else [],
        "omit": row.get("omit_from_final_grade") is True, "grading_type": _text(row.get("grading_type"), 40),
        # How it is handed in: until when, the kinds of file it takes, and whether one hands it in for a group.
        "lock_at": _text(row.get("lock_at"), 40), "extensions": [_text(one, 12) for one in row["allowed_extensions"]][:20] if isinstance(row.get("allowed_extensions"), list) else [], "group": bool(_ident(row.get("group_category_id"))),
        "submission": {"workflow_state": _text(handed.get("workflow_state"), 40), "score": _number(handed.get("score")), "submitted_at": _text(handed.get("submitted_at"), 40),
                       "missing": handed.get("missing") is True, "late": handed.get("late") is True, "excused": handed.get("excused") is True,
                       "attempt": _number(handed.get("attempt")), "extra": _number(handed.get("extra_attempts")),
                       **({"typed": _typed(handed)} if typed and _typed(handed) else {})} if handed else None,
    }


def _when(value) -> float | None:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000 if isinstance(value, str) and value else None
    except ValueError:
        return None


def span(row: dict) -> tuple[float | None, float | None]:
    """When a course runs: its term's dates where the term has any, else the course's own."""
    term = row.get("term") if isinstance(row.get("term"), dict) else {}
    of = term if term.get("start_at") or term.get("end_at") else row
    return _when(of.get("start_at")), _when(of.get("end_at"))


def live(rows: list[dict], at: float) -> list[bool]:
    """Which courses are read whole: every one that is not over, and those of the newest term that has begun (between
    two terms that is the one just ended). The work of a course of a term long over is never asked for."""
    spans = [span(row) for row in rows]
    begun = [start for start, _ in spans if start is not None and start <= at]
    newest = max(begun) if begun else None
    return [end is None or end >= at or (newest is not None and start == newest) for start, end in spans]


def _rules(rules) -> dict:
    """The rules a part of the grade keeps (its lowest scores dropped), as numbers only."""
    if not isinstance(rules, dict):
        return {}

    def count(value) -> int:
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return value if isinstance(value, int) and not isinstance(value, bool) and 0 < value < 50 else 0

    kept = [_ident(one) for one in rules["never_drop"]] if isinstance(rules.get("never_drop"), list) else []
    return {"drop_lowest": count(rules.get("drop_lowest")), "drop_highest": count(rules.get("drop_highest")), "never_drop": [one for one in kept if one][:50]}


def _course(row: dict, skipped: str = "", over: bool = False) -> dict:
    term = row.get("term") if isinstance(row.get("term"), dict) else {}
    mine = [{"type": _text(one.get("type"), 40), "computed_current_score": _number(one.get("computed_current_score")), "computed_current_grade": _text(one.get("computed_current_grade"), 20),
             "computed_final_score": _number(one.get("computed_final_score")), "computed_final_grade": _text(one.get("computed_final_grade"), 20)}
            for one in (one if isinstance(one, dict) else {} for one in row["enrollments"][:5])] if isinstance(row.get("enrollments"), list) else []
    return {"id": _ident(row.get("id")), "name": _text(row.get("name")), "code": _text(row.get("course_code")), "term": _text(term.get("name"), 60), "term_start": _text(term.get("start_at"), 40),
            "term_end": _text(term.get("end_at"), 40), "start": _text(row.get("start_at"), 40), "end": _text(row.get("end_at"), 40), "syllabus": "" if skipped else _text(row.get("syllabus_body"), MOST_TEXT),
            "enrollments": mine, "weighted": row.get("apply_assignment_group_weights") is True, "hides_total": row.get("hide_final_grades") is True, **({"skipped": skipped} if skipped else {}),
            **({"over": True} if over else {})}


def _tabs(rows: list) -> list[dict]:
    """A course's own menu, as the site lists it: each line's name, whether it is the site's own or leads to another site, and whether it is hidden."""
    return [{"id": _text(one.get("id"), 80), "label": _text(one.get("label"), 120), "type": _text(one.get("type"), 20), "html_url": _text(one.get("html_url"), 500), "hidden": one.get("hidden") is True}
            for one in [one for one in rows if isinstance(one, dict)][:MOST_TABS]]


def _wiki(rows: list) -> list[dict]:
    """A course's own pages, its front page first: each one's title and its words, as much as there is room for."""
    pages, room, out = [one for one in rows if isinstance(one, dict)], MOST_WIKI_TEXT, []
    for one in [*[one for one in pages if one.get("front_page") is True], *[one for one in pages if one.get("front_page") is not True]][:MOST_WIKI]:
        body = _text(one.get("body"), min(WIKI_TEXT, room))
        room -= len(body)
        out.append({"title": _text(one.get("title"), 200), "url": _text(one.get("url"), 200), "front": one.get("front_page") is True, "body": body})
    return out


def signed_in(fetch, origin: str, pause) -> tuple[str, str]:
    """Whether the site knows who is asking: one question. ("ok", their number there) when it does."""
    who = ask(fetch, origin, LISTS["self"](), pause)
    if who["how"] != "ok":
        return (who["how"], who.get("why", "")) if who["how"] in STOPS else ("not_it", "")
    return ("ok", _ident(who["data"]["id"])) if isinstance(who["data"], dict) and _ident(who["data"].get("id")) else ("not_it", "")


def _groups(rows: list, typed: bool) -> list[dict]:
    return [{"id": _ident(one.get("id")), "name": _text(one.get("name")), "weight": _number(one.get("group_weight")), "rules": _rules(one.get("rules")),
             "assignments": [_work(work, typed) for work in (one["assignments"] if isinstance(one.get("assignments"), list) else []) if isinstance(work, dict) and _ident(work.get("id"))]}
            for one in rows if isinstance(one, dict)]


def one_look(fetch, origin: str, course: str, me: str, hear, pause, typed: bool = False) -> tuple[str, str]:
    """One course's work again, between two readings: a single list."""
    groups = listed(fetch, origin, LISTS["groups"](course), pause)
    if groups["how"] in STOPS:
        return groups["how"], groups["why"]
    if groups["how"] == "ok":
        hear({"type": "look", "site": origin, "course": course, "me": me, "groups": _groups(groups["rows"], typed)})
    return "read", ""


def whole_reading(fetch, origin: str, hear, at: float, pause, typed: bool = False, me: str = "") -> tuple[str, str]:
    """A reading: every course, its work and its materials, handed over a course at a time. How it ended, in a word. `me`: who the site said is asking.
    `typed`: with what the user typed there as their answers, which the lists carry anyway."""
    courses = listed(fetch, origin, LISTS["courses"](), pause)
    if courses["how"] != "ok":
        return (courses["how"], courses["why"]) if courses["how"] in STOPS else ("not_it", "")
    report = [{"list": "courses", "count": len(courses["rows"]), "more": courses.get("more") is True}]
    open_ones = [row for row in courses["rows"] if isinstance(row, dict) and _ident(row.get("id")) and not row.get("access_restricted_by_date")]

    # A course that ended lately is still read whole: its last grades are posted after it ends, and the site calls it over the day its term closes.
    def lately(row: dict) -> bool:
        end = span(row)[1]
        return end is not None and at - LATELY_MS <= end < at

    whole = [yes or lately(row) for row, yes in zip(open_ones, live(open_ones, at))]
    mine = [(row, False) for row, yes in zip(open_ones, whole) if yes]
    # A course the site still lists as open though its term is long over: handed on by its name, term and grade, and none of its work is asked for.
    over = [row for row, yes in zip(open_ones, whole) if not yes]
    # The courses that are over, by the site's own word: one more list.
    finished = listed(fetch, origin, LISTS["finished"](), pause)
    if finished["how"] in STOPS:
        return finished["how"], finished["why"]
    report.append({"list": "finished", "how": finished["how"], "count": len(finished["rows"])})
    # Shut to the student by its dates: it says neither its name nor its grade any more. What was read of it before is kept, and nothing is handed over in its place.
    shut = [_ident(row.get("id")) for row in courses["rows"] if isinstance(row, dict) and _ident(row.get("id")) and row.get("access_restricted_by_date")]
    known = {*(_ident(row.get("id")) for row in open_ones), *shut}
    for row in finished["rows"]:
        if isinstance(row, dict) and _ident(row.get("id")) and _ident(row.get("id")) not in known:
            known.add(_ident(row.get("id")))
            if row.get("access_restricted_by_date"):
                shut.append(_ident(row.get("id")))
            elif lately(row):
                mine.append((row, True))
            else:
                over.append(row)
    # More than are read at one reading: first those of a term that is running, then those that have a term at all. An organisation's or a training's shell has none.
    rank = lambda one: 0 if (span(one[0])[0] or 0) <= at and span(one[0])[1] is not None and span(one[0])[1] >= at else 1 if span(one[0])[1] is not None else 2  # noqa: E731
    first = sorted(range(len(mine)), key=lambda nth: rank(mine[nth]))[:MOST_COURSES]
    read = [mine[nth] for nth in sorted(first)]
    left = [_text(row.get("name"), 80) or _text(row.get("course_code"), 80) for nth, (row, _) in enumerate(mine) if nth not in first]
    past = over[:MOST_PAST]
    for row in past:
        hear({"type": "course", "site": origin, "course": {**_course(row, "past"), "groups": [], "modules": [], "trouble": {}}})
    for row, ended in read:
        course = {**_course(row, "", ended), "groups": [], "modules": [], "tabs": [], "pages": [], "trouble": {}}
        groups = listed(fetch, origin, LISTS["groups"](course["id"]), pause)
        if groups["how"] in STOPS:
            return groups["how"], groups["why"]
        if groups["how"] == "ok":
            course["groups"] = _groups(groups["rows"], typed)
        else:
            course["trouble"]["groups"] = groups["how"]
        modules = listed(fetch, origin, LISTS["modules"](course["id"]), pause)
        if modules["how"] in STOPS:
            return modules["how"], modules["why"]
        if modules["how"] == "ok":
            course["modules"] = [{"name": _text(one.get("name")), "items": [{"title": _text(item.get("title")), "type": _text(item.get("type"), 40), "html_url": _text(item.get("html_url"), 500), "external_url": _text(item.get("external_url"), 500),
                                                                              # Which of the course's files a line of its materials is, so a syllabus kept there can be read as one linked from its own page is.
                                                                              "file": _ident(item.get("content_id")) if item.get("type") == "File" else ""}
                                                                             for item in (item if isinstance(item, dict) else {} for item in (one["items"] if isinstance(one.get("items"), list) else [])[:200])]}
                                 for one in [one for one in modules["rows"] if isinstance(one, dict)][:200]]
        else:
            course["trouble"]["modules"] = modules["how"]
        tabs = listed(fetch, origin, LISTS["tabs"](course["id"]), pause, 1)
        if tabs["how"] in STOPS:
            return tabs["how"], tabs["why"]
        if tabs["how"] == "ok":
            course["tabs"] = _tabs(tabs["rows"])
        else:
            course["trouble"]["tabs"] = tabs["how"]
        pages = listed(fetch, origin, LISTS["pages"](course["id"]), pause, 2)
        if pages["how"] in STOPS:
            return pages["how"], pages["why"]
        if pages["how"] == "ok":
            course["pages"] = _wiki(pages["rows"])
        else:
            course["trouble"]["pages"] = pages["how"]
        report.append({"course": course["id"], "groups": groups["how"], "work": sum(len(one["assignments"]) for one in course["groups"]), "modules": modules["how"], "tabs": tabs["how"], "pages": pages["how"]})
        # A course none of whose lists could be read is not handed over: what was read of it before is then kept.
        if groups["how"] == "ok" or modules["how"] == "ok":
            hear({"type": "course", "site": origin, "course": course})
    hear({"type": "read", "site": origin, "kind": KIND, "listed": [*(_ident(row.get("id")) for row in [*(row for row, _ in read), *past]), *shut], "report": report, **({"me": me} if me else {}),
          **({"partly": True} if finished["how"] != "ok" else {})})
    return "read", left_out(left)


def left_out(names: list[str]) -> str:
    """What is said of the courses a reading had no room for."""
    if not names:
        return ""
    more = f" and {len(names) - 3} more" if len(names) > 3 else ""
    return f"It reads {MOST_COURSES} courses at most. Not read: {', '.join(names[:3])}{more}"


def one_file(tab, origin: str, course: str, which: str, hear, pause) -> str:
    """One file an assignment links to: where it is, is asked of the site itself. "" when it was said (kept, or why not);
    else what stopped the asking."""
    failed = lambda why: hear({"type": "file", "site": origin, "course": course, "file": which, "failed": why})  # noqa: E731
    about = ask(tab.fetch, origin, LISTS["file"](course, which), pause)
    if about["how"] != "ok":
        if about["how"] in STOPS:
            return about["how"]
        failed("The site no longer has this file." if about["how"] == "gone" else "The site doesn't let you open this file." if about["how"] == "refused" else "The site didn't say where this file is.")
        return ""
    said = about["data"] if isinstance(about["data"], dict) else {}
    if said.get("locked_for_user") is True:
        failed("The file is locked for now.")
        return ""
    if _number(said.get("size")) is not None and said["size"] > MOST_FILE_BYTES:
        failed("It is too big for Noir to keep.")
        return ""
    try:
        where = urlsplit(urljoin(origin, str(said.get("url") or "")))
    except ValueError:
        where = None
    if not where or where.scheme != "https" or not where.hostname:
        failed("The site didn't say where this file is.")
        return ""
    if where.netloc != urlsplit(origin).netloc and not where.hostname.endswith(FILE_STORES):
        failed(ELSEWHERE)
        return ""
    pause()
    try:
        raw = tab.load(where.geturl())
    except Trouble:
        raw = None
    if raw is None:
        failed("The file couldn't be fetched from where the site keeps it.")
    elif len(raw) > MOST_FILE_BYTES:
        failed("It is too big for Noir to keep.")
    else:
        # One that came with nothing in it is said so by what keeps it (host.py), as for the helper.
        hear({"type": "file", "site": origin, "course": course, "file": which, "name": _text(said.get("display_name") or said.get("filename"), 200), "mime": _text(said.get("content-type"), 100),
              "data": base64.b64encode(raw).decode("ascii")})
    return ""


# ---------------------------------------------------------------- Noir's side of it


class OwnBrowser:
    """Noir's own browser as the connections see it: signed in to by the user in a window, then read with none.
    It answers to what the helper's side answers to (`status`, `handed`, `changed`, `want`, `again`, `remove`)."""

    practice = False

    def __init__(self, folder: Path, now=None, starter=None, pause=None, nap=None, here: bool | None = None):
        self.folder = Path(folder)
        self._now = now or _utc
        self._starter = starter or Chromium()
        self._waits = pause or (lambda: time.sleep(PAUSE_SECONDS))
        self._nap = nap
        self._here = sys.platform == "win32" if here is None else here
        self._host = Host(self.folder, send=lambda message: None, clock=lambda: _stamp(self._now()))  # what was read is kept as the helper's is
        self._host.status["version"] = VERSION  # who read, said with each reading
        self._kept = Helper(self.folder, registry=MemoryRegistry(), now=self._now, here=False)  # only for reading that back
        self._one = threading.Lock()  # one browser on the profile at a time
        self._guard = threading.Lock()  # what is asked for
        self._asked = False
        self._wanted: list[dict] = []
        self._looks: list[tuple[str, str]] = []  # one course each, asked for after its hand-in page was opened
        self._doing = ""  # signing, checking or reading, while it is; kept in memory only
        self._window = None  # the sign-in window, while it is open
        self._given_up = False
        self.typed = False  # whether what the user typed there is kept too: only once they agreed to it, which the connections know (`let_typed`)
        self._wake, self._stop = threading.Event(), threading.Event()
        self._thread = None
        self._browser = None  # the driven browser, while there is one
        self._leaving = False  # all of it is being forgotten: nothing more is asked, and nothing more is kept
        self._tried = None  # when the last reading by itself was begun, where nothing could be written down of it

    def _pause(self) -> None:
        """Between two questions. Where everything is being forgotten meanwhile, there is no next one."""
        self._waits()
        if self._leaving:
            raise Trouble(GIVEN_UP)

    def _hear(self, message: dict) -> None:
        """What a reading hands over, kept as the helper's is; nothing once all of it is being forgotten."""
        if self._leaving:
            raise Trouble(GIVEN_UP)
        self._host.hear(message)

    # -- what is kept beside the readings

    def _about(self) -> dict:
        return read_json(self.folder / KEPT, {})

    def _note(self, **more) -> None:
        try:
            write_whole(self.folder / KEPT, json.dumps({**self._about(), **more}))
        except OSError:
            pass

    def _profile(self, browser: str) -> Path:
        return self.folder / "profiles" / browser.lower()

    def _found(self):
        """The browser to run: the one that was signed in with where it is still installed, else the first there is."""
        try:
            name = str(self._about().get("browser") or "")
            return ((self._starter.find(name) if name else None) or self._starter.find()) if self._here else None
        except Exception:
            return None

    def _stands(self, site: str) -> dict:
        for one in read_json(self.folder / "status.json", {}).get("sites", []):
            if isinstance(one, dict) and one.get("site") == site:
                return one
        return {}

    def _say(self, site: str, state: str, why: str = "") -> None:
        if self._leaving:
            return
        try:
            self._host.hear({"type": "status", "version": VERSION, "sites": [{"site": site, "kind": KIND, "state": state, "at": _stamp(self._now()), "why": why}]})
        except OSError:
            pass

    def status(self) -> dict:
        """Whether there is a browser to run, which site it reads and how that stands. Never anything of the sign-in."""
        site = str(self._about().get("site") or "")
        found, stands = self._found(), self._stands(site) if site else {}
        state = "not_here" if not self._here else self._doing or ("no_browser" if not found else stands.get("state") or "none")
        return {"here": self._here, "browser": found[0] if found else "", "site": site, "host": urlsplit(site).netloc, "state": state, "says": STATES.get(state, ""),
                "at": str(stands.get("at") or ""), "why": str(stands.get("why") or "") if not self._doing else "", "every": EVERY_SECONDS}

    def handed(self, kind: str) -> tuple[dict | None, dict]:
        return self._kept.handed(kind)

    def changed(self) -> tuple:
        told = self.status()
        return (self._kept.changed(), told["state"], told["at"])

    # -- the sign-in, in a window nothing drives

    def sign_in(self, site: str, done, moved=None) -> dict:
        """Open the sign-in window on the site. `done(how, why, signed)` is told once the window is closed and the site
        has been asked who is there: "read" when everything was read, or how it went instead; `signed` whenever the site
        knew who was asking. Nothing is read, and nothing kept, before that. `moved()` is told when the window has
        closed and the asking begins, so a card can say so."""
        if not self._here:
            return {"ok": False, "why": NOT_HERE_YET}
        if not A_SITE.match(str(site)):
            return {"ok": False, "why": NOT_A_SITE}
        found = self._found()
        if not found:
            return {"ok": False, "why": NO_BROWSER}
        with self._guard:
            if self._doing in ("signing", "checking"):
                return {"ok": False, "why": ALREADY_SIGNING}
            self._doing, self._given_up = "signing", False
        threading.Thread(target=self._signing, args=(site, found, done, moved), name="noir-own-sign-in", daemon=True).start()
        return {"ok": True}

    def _signing(self, site: str, found: tuple[str, str], done, moved=None) -> None:
        how, why, signed = "failed", NOT_STARTED, False
        with self._one:  # a reading under way ends first
            self._leaving = False  # whatever was being forgotten is over
            try:
                name, exe = found
                profile = self._profile(name)
                why = self._prepare(name, exe, profile)
                if not why and not self._given_up:
                    forget_tabs(profile)
                    self._window = self._starter.window(exe, profile, site + "/")
                    self._window.wait()  # until the user closes it
                    self._window = None
                    if not self._given_up:
                        self._doing = "checking"
                        if moved:
                            try:
                                moved()
                            except Exception:
                                pass
                        how, why, signed = self._run(site, name, exe, profile, read=True, files=[], first=True)
                if self._given_up:
                    how, why = "given_up", ""
            except Exception:  # whatever went wrong with the browser: said plainly, and nothing of it kept
                how, why = "failed", NOT_STARTED
            finally:
                self._doing, self._window = "", None
        try:
            done(how, why, signed)
        except Exception:
            pass

    def _prepare(self, name: str, exe: str, profile: Path) -> str:
        """Set this browser to continue where it left off, on its own settings page, once: without it a sign-in with no
        date on it is not kept when the window closes. "" when it is set; else why not."""
        if name in self._about().get("prepared", []) and profile.is_dir():
            return ""
        profile.mkdir(parents=True, exist_ok=True)
        forget_tabs(profile)
        browser, kept = Driven(self._starter.driven(exe, profile), self._nap), False
        try:
            tab = browser.at_settings(name)
            for _ in range(25):  # the settings page's own parts take a moment to be there
                try:
                    said = json.loads(tab.run(KEEP_SIGN_IN) or "{}")
                except ValueError:
                    said = {}
                if said.get("ok") is True and said.get("now") == 1:
                    kept = True
                    break
                (self._nap or (lambda: time.sleep(NAP_SECONDS)))()
        except Trouble:
            kept = False
        finally:
            browser.close()
        if not kept:
            return NOT_KEPT
        self._note(prepared=sorted({*self._about().get("prepared", []), name}))
        return ""

    def show(self) -> None:
        """Bring the sign-in window forward."""
        window = self._window
        if window is not None:
            try:
                self._starter.front(window)
            except Exception:
                pass

    def cancel(self) -> None:
        """Give up on a sign-in: its window is closed, and nothing is asked of the site."""
        with self._guard:
            self._given_up = True  # with no sign-in under way this changes nothing: the next one begins afresh
        window = self._window
        if window is not None:
            try:
                self._starter.shut(window)
            except Exception:
                pass

    # -- a reading, with no window

    def _run(self, site: str, name: str, exe: str, profile: Path, read: bool, files: list[dict], first: bool = False, looks: list[str] | None = None) -> tuple[str, str, bool]:
        """One start of the driven browser: who is there, then a reading, then the files asked for. How it ended, why, and
        whether the site knew who was asking."""
        forget_tabs(profile)
        browser = self._browser = Driven(self._starter.driven(exe, profile), self._nap)
        state, why, signed = "unreached", "", False
        try:
            tab = browser.at_site(site)
            if tab.origin != site:
                state, why = "moved", MOVED.format(host=urlsplit(tab.origin).netloc or "another site")
            else:
                state, me = signed_in(tab.fetch, site, self._pause)
                signed, why = state == "ok", "" if state == "ok" else me
                if signed:
                    if first:  # the sign-in is kept now: a site that then can't be read is still one the user is signed in to
                        self._note(site=site, browser=name)
                    state, why = whole_reading(tab.fetch, site, self._hear, self._now().timestamp() * 1000, self._pause, self.typed, me) if read else ("read", "")
                    for course in (looks or []) if state == "read" and not read else []:  # a whole reading has them already
                        state, why = one_look(tab.fetch, site, course, me, self._hear, self._pause, self.typed)
                        if state != "read":
                            break
                    for one in files if state == "read" else []:
                        stopped = one_file(tab, site, one["course"], one["file"], self._hear, self._pause)
                        if stopped:
                            state, why = stopped, ""
                            break
        except Trouble:
            state, why = "unreached", NOT_STARTED
        except Exception:
            # The site answered and what it said couldn't be kept: a full disk, a file held open. Said, and tried again when the next
            # reading is due. Left unsaid, the browser was started again every twenty seconds (review, 26 December 2026).
            state, why = "unreached", NOT_WRITTEN
        finally:
            self._browser = None
            browser.close()
        if (signed or not first) and (read or files or state != "read"):  # a first sign-in that didn't take leaves nothing behind, not even how it went; a look at one course is no reading
            self._say(site, state, why)
        return state, why, signed

    def _due(self, stands: dict) -> bool:
        """Whether it is time to read by itself. Signed out, turned away or at the wrong address, it never is."""
        state = stands.get("state") or ""
        if state not in ("read", "unreached", "slow"):
            return False
        if self._tried is not None and 0 <= (self._now() - self._tried).total_seconds() < EVERY_SECONDS:
            return False  # tried lately, whatever could be written down of it
        try:
            since = (self._now() - datetime.fromisoformat(str(stands.get("at", "")).replace("Z", "+00:00"))).total_seconds()
        except ValueError:
            return True
        return since >= (SLOW_SECONDS if state == "slow" else EVERY_SECONDS)

    def turn(self) -> bool:
        """One look at whether there is something to do, and doing it: a reading that is due or asked for, and the files
        asked for. Whether the browser was started."""
        about = self._about()
        site, name = str(about.get("site") or ""), str(about.get("browser") or "")
        found = self._found()
        if not site or not found or self._doing:
            return False
        with self._guard:
            asked, wanted, looks = self._asked, [one for one in self._wanted if one["site"] == site], [course for where, course in self._looks if where == site]
        stands = self._stands(site)
        reading = asked or self._due(stands)
        if not reading and not ((wanted or looks) and stands.get("state") == "read"):
            return False
        if not self._one.acquire(blocking=False):
            return False  # the sign-in window is open: asked again at the next look
        try:
            self._doing = "reading"
            if reading:
                self._tried = self._now()
            # Another browser than the one signed in with (that one was removed): nobody is signed in there.
            if found[0] != name or found[0] not in about.get("prepared", []) or not self._profile(found[0]).is_dir():
                self._say(site, "signed_out")
            else:
                self._run(site, found[0], found[1], self._profile(found[0]), read=reading, files=wanted, looks=looks)
            return True
        finally:
            with self._guard:  # however it went: what was asked for was tried, and is not tried again every few seconds
                self._asked = False
                self._wanted = [one for one in self._wanted if one not in wanted]  # each was fetched, or said why not: asked for no more
                self._looks = [one for one in self._looks if one[1] not in looks]
            self._doing = ""
            self._one.release()

    def want(self, read: bool = False, files=()) -> None:
        """Ask for a reading now, or for files: each {"site", "course", "file"}, the course and file by their numbers."""
        with self._guard:
            self._asked = self._asked or bool(read)
            for one in files:
                mine = {"site": str(one.get("site", "")), "course": str(one.get("course", "")), "file": str(one.get("file", ""))}
                got = read_json(self.folder / "sites" / site_dir(mine["site"]) / "files.json", {})
                if A_NUMBER.fullmatch(mine["course"]) and A_NUMBER.fullmatch(mine["file"]) and mine not in self._wanted and f"{mine['course']}/{mine['file']}" not in got:
                    self._wanted.append(mine)
            self._wanted = self._wanted[-MAX_WANTED:]
        self._wake.set()

    def look(self, site: str, course: str) -> None:
        """Ask for one course's work to be looked at again now."""
        with self._guard:
            if A_NUMBER.fullmatch(str(course)) and (str(site), str(course)) not in self._looks:
                self._looks = [*self._looks, (str(site), str(course))][-MAX_WANTED:]
        self._wake.set()

    def let_typed(self, on: bool) -> None:
        self.typed = on is True

    def again(self, site: str, course: str, file: str) -> None:
        """Forget that a file couldn't be fetched, and ask for it once more."""
        where = self.folder / "sites" / site_dir(site) / "files.json"
        index = read_json(where, {})
        if isinstance(index.get(f"{course}/{file}"), dict) and index[f"{course}/{file}"].get("failed"):
            index.pop(f"{course}/{file}")
            try:
                write_whole(where, json.dumps(index))
            except OSError:
                return
        self.want(files=[{"site": site, "course": course, "file": file}])

    # -- while Noir is open

    def start(self) -> None:
        """Look every so often whether a reading is due. Only while a window of Noir's is open."""
        if self._thread is not None or not self._here:
            return

        def loop():
            while not self._stop.is_set():
                try:
                    self.turn()
                except Exception:
                    pass  # one bad turn mustn't end the looking
                self._wake.wait(TURN_SECONDS)
                self._wake.clear()

        self._thread = threading.Thread(target=loop, name="noir-own-reading", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        self.cancel()

    def remove(self) -> None:
        """Forget all of it: the sign-in goes with the browser's profile, and what was read goes too."""
        if not self.folder.exists() and not self._doing:
            return
        self._leaving = True
        self.cancel()
        browser = self._browser
        if browser is not None:
            # A reading under way is ended here and now: waited for and then given up on, it wrote everything back after the folder was gone.
            try:
                browser.cut()
            except Exception:
                pass  # it has just ended by itself
        got = self._one.acquire(timeout=END_SECONDS + ANSWER_SECONDS)
        try:
            with self._guard:
                self._asked, self._wanted, self._looks, self._tried = False, [], [], None
            self._host.pending.clear()
            for turn in range(FORGET_TRIES):  # the browser lets go of its files a moment after it ends
                shutil.rmtree(self.folder, ignore_errors=True)
                if not self.folder.exists():
                    break
                time.sleep(0.3)
        finally:
            if got:
                self._one.release()
                self._leaving = False


class PracticeOwn:
    """A practice run's own browser: made up, signed in at once, and nothing is started or kept."""

    practice = True

    def __init__(self, now=None):
        self._now = now or _utc
        self.folder = None
        self._site = ""

    def status(self) -> dict:
        state = "read" if self._site else "none"
        return {"here": True, "browser": "Chrome", "site": self._site, "host": urlsplit(self._site).netloc, "state": state, "says": STATES[state], "at": _stamp(self._now()) if self._site else "", "why": "", "every": EVERY_SECONDS}

    def sign_in(self, site: str, done, moved=None) -> dict:
        if not A_SITE.match(str(site)):
            return {"ok": False, "why": NOT_A_SITE}
        self._site = site
        done("read", "", True)
        return {"ok": True}

    def handed(self, kind: str) -> tuple[dict | None, dict]:
        return None, {}  # a practice run's reading is the place's own made-up one (Connection.practice_handed)

    def changed(self) -> tuple:
        return ()

    def want(self, read: bool = False, files=()) -> None:
        pass

    def again(self, site: str, course: str, file: str) -> None:
        pass

    def look(self, site: str, course: str) -> None:
        pass

    def show(self) -> None:
        pass

    def cancel(self) -> None:
        pass

    def start(self) -> None:
        pass

    def stop(self) -> None:
        pass

    def turn(self) -> bool:
        return False

    def let_typed(self, on: bool) -> None:
        pass

    def remove(self) -> None:
        self._site = ""


__all__ = ["FOLDER", "MAY_SEND", "SCRIPTS", "ASK", "WHERE", "KEEP_SIGN_IN", "LISTS", "STATES", "WHY_NOT", "Chromium", "Pipe", "Driven", "Tab", "Trouble", "OwnBrowser", "PracticeOwn",
           "ask", "listed", "following", "signed_in", "whole_reading", "one_look", "one_file", "forget_tabs", "window_args", "driven_args", "span", "live"]
