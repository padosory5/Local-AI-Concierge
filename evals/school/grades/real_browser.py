"""Noir's own browser, played with the real Chrome and Edge against a made-up school (23 December 2026).

Nothing here is the user's: each browser runs on a throwaway profile in a temporary folder, reaches only the made-up
Canvas and file store of `school.js` on this computer (every other name leads nowhere), and is the real
`concierge.browser.own.OwnBrowser` with the real `Chromium` and its pipe. The made-up school's certificate is trusted
by its key alone, by those browsers only.

The sign-in window can't be driven, by design, so a person is played from outside it: the made-up school is told (by
asking this computer directly) that whoever loads its front page next is signed in, as someone signing in there would
be; and the window is closed the way a person closes one, by its own close message. For the play it opens off the
screen's edge, so nothing appears over what the user is doing.

This is the play of evals/school/own-browser, on a made-up school that also has what the build of 24 December 2026 reads:
each course's own menu and pages, and a course that ended three days ago, whose grade's make-up is on its front page.

    python evals/school/grades/real_browser.py      # writes real_browser.json beside it
"""

from __future__ import annotations

import ctypes
import json
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from concierge.browser import own  # noqa: E402
from concierge.connections import canvas_whole  # noqa: E402

# Who is there, the courses, the ones that are over; then each course read whole: its work, its materials, its own menu, its own pages.
# The two courses of the term in progress, and the one that ended three days ago.
LISTS = ["/api/v1/users/self", "/api/v1/courses", "/api/v1/courses", *(f"/api/v1/courses/{course}/{which}" for course in (1, 2, 7) for which in ("assignment_groups", "modules", "tabs", "pages"))]
ICON = "/favicon.ico"  # a browser asks a site for its icon by itself when it opens a page there


class School:
    def __init__(self):
        self.proc = subprocess.Popen(["node", str(HERE / "school.js")], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.told = json.loads(self.proc.stdout.readline())
        self.site = self.told["site"]
        rules = ", ".join([f"MAP {name} 127.0.0.1:{self.told['port']}" for name in self.told["names"].values()] + ["MAP * ~NOTFOUND", "EXCLUDE 127.0.0.1"])
        # Only for the play: the made-up names lead to this computer and every other name nowhere; the made-up certificate is
        # taken by its key; and the sign-in window opens off the screen's edge.
        self.switches = (f"--ignore-certificate-errors-spki-list={self.told['pin']}", f"--host-resolver-rules={rules}", "--window-position=-3000,-3000", "--window-size=700,500")

    def ask(self, path: str):
        context = ssl.create_default_context()
        context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
        request = urllib.request.Request(f"https://127.0.0.1:{self.told['port']}{path}", headers={"Host": self.told["names"]["canvas"]})
        return json.loads(urllib.request.urlopen(request, context=context, timeout=5).read())

    def agents(self):
        return self.ask("/__agents")

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(5)


def close_as_a_person_does(pid: int) -> int:
    user, found = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(window, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid and user.IsWindowVisible(window):
            found.append(window)
        return True

    user.EnumWindows(each, 0)
    for window in found:
        user.PostMessageW(window, 0x0010, 0, 0)
    return len(found)


def until(done, seconds=40, what=""):
    end = time.monotonic() + seconds
    while not done():
        if time.monotonic() > end:
            raise TimeoutError(what or "it never came")
        time.sleep(0.2)


def play(name: str, exe: str, school: School) -> dict:
    checks: dict[str, bool] = {}
    folder = Path(tempfile.mkdtemp(prefix="noir-own-play-"))
    starter = own.Chromium(switches=school.switches)
    starter.find = lambda: (name, exe)  # this browser, whichever would be found first
    mine = own.OwnBrowser(folder / "own", starter=starter)
    site = school.site
    seen = len(school.agents())

    def since():
        nonlocal seen
        rows = school.agents()[seen:]
        seen += len(rows)
        return rows

    def sign_in(signed: bool = True):
        said, over = [], threading.Event()
        if signed:
            school.ask("/__arm")
        began = mine.sign_in(site, lambda how, why, ok: (said.append((how, why, ok)), over.set()))
        assert began["ok"], began
        until(lambda: mine._window is not None and any(row["path"] == "/" for row in school.agents()[seen:]), what="the sign-in window never loaded the school's front page")
        while_open = {"state": mine.status()["state"], "rows": since()}
        time.sleep(1.5)
        closed = close_as_a_person_does(mine._window.pid)
        assert over.wait(90), "nothing was said after the window closed"
        return said[0], while_open, closed

    try:
        # 1. Before anything: nothing was asked of the school, and there is no profile.
        checks["nothing is asked and nothing exists before the user signs in"] = since() == [] and not (folder / "own").exists()

        # 2. The sign-in window: an ordinary window on the school's own page, with nothing driving it.
        said, while_open, closed = sign_in()
        front = [row for row in while_open["rows"] if row["path"] == "/"]
        checks["the sign-in window is an ordinary window: it does not call itself a driven browser"] = len(front) == 1 and "Headless" not in front[0]["agent"] and closed >= 1
        checks["while the window is open the school is asked for its front page and nothing else"] = {row["path"] for row in while_open["rows"]} <= {"/", ICON} and while_open["state"] == "signing"

        # 3. Closed, signed in: the sign-in outlasted the window, and everything was read by a browser with no window.
        rows = since()
        lists = [row["path"] for row in rows if row["path"] != ICON]
        checks["closed signed in: the sign-in lasted and everything was read"] = said == ("read", "", True) and mine.status()["state"] == "read"
        # The page is opened on one of the site's own list addresses, so that address is asked once to open it and once more as the first question.
        checks["it asks who is there, then the helper's lists in the helper's order, and nothing else of the school"] = lists == [LISTS[0], *LISTS]
        checks["every question carried the sign-in, and the browser said what it is"] = all(row["signed"] and "HeadlessChrome" in row["agent"] for row in rows if row["path"] != ICON)
        handed, files = mine.handed("canvas")
        told = canvas_whole.items_of(handed, mine._now()) if handed else {"items": [], "standing": []}
        checks["what it read is what reads a course site whole: the work, and where the user stands"] = bool(handed) and len(handed["courses"]) >= 2 and len(told["items"]) >= 3 and files == {}
        # 3b. What this build added to a reading (24 December 2026): each course's own menu and pages, and a course that ended lately read whole.
        courses = {course["id"]: course for course in (handed or {}).get("courses", [])}
        bio, ended = courses.get("1", {}), courses.get("7", {})
        checks["each course's own menu is handed over by named fields, hidden lines said as hidden"] = [(tab["label"], tab["type"], tab["hidden"]) for tab in bio.get("tabs", [])] == [
            ("Home", "internal", False), ("Assignments", "internal", False), ("Gradescope", "external", False), ("Old tool", "external", True)] and "NOT-HANDED-ON" not in json.dumps(handed)
        checks["its own pages come with their words, the front page first"] = [page["title"] for page in ended.get("pages", [])] == ["Statistics: start here", "Week 1"] and bio.get("pages", [{}])[0].get("body") == "<p>Welcome to BIO 201.</p>"
        checks["a course that ended three days ago is read whole, said as over, and one long over is not"] = ended.get("over") is True and "skipped" not in ended and bool(ended.get("groups")) and courses.get("6", {}).get("skipped") == "past" and not courses.get("6", {}).get("groups")
        stat = next((line for line in told["standing"] if line["course"] == "STAT 220"), {})
        sheet = canvas_whole.course_sheet(handed, "STAT 220") if handed else {}
        made = next((one for one in canvas_whole.makeup(handed) if one["course"] == "STAT 220"), {}) if handed else {}
        checks["its final grade is said as final, and how its grade is made up is read from its front page"] = stat.get("score") == "99.0" and stat.get("final") is True and sheet.get("shares_from") == "the page \u201cStatistics: start here\u201d" and [
            (part["name"], part["weight"]) for part in made.get("shares", [])] == [("Homework", "20"), ("Midterms", "40"), ("Final exam", "40")]
        checks["the course's page lists its menu, the other site first among what it uses"] = [line["label"] for line in sheet.get("menu", [])] == ["Home", "Gradescope"] and sheet["menu"][1]["outside"] is True

        # 4. A file an assignment links to: where it is, is asked of the site, and it is loaded from where the site keeps its files.
        mine.want(files=[{"site": site, "course": "1", "file": "5"}])
        turned = mine.turn()
        rows = since()
        kept = mine.handed("canvas")[1].get("1/5", {})
        checks["a file is fetched on Noir's ask, from the site's own file store"] = turned and Path(kept.get("path", "nowhere")).is_file() and Path(kept["path"]).read_bytes().decode("utf-8") == school.told["handout"]
        checks["for a file the school is asked where it is, and nothing else"] = [row["path"] for row in rows if row["path"] != ICON] == [LISTS[0], LISTS[0], "/api/v1/courses/1/files/5", "/files/5/download"]

        # 5. The sign-in runs out at the school: one question, and nothing more is read. What was read stays.
        school.ask("/__end")
        mine.want(read=True)
        mine.turn()
        rows = since()
        checks["signed out: it asks who is there and stops, and says it needs the sign-in"] = [row["path"] for row in rows if row["path"] != ICON] == [LISTS[0], LISTS[0]] and mine.status()["state"] == "signed_out"
        checks["signed out: what was read before stays, and nothing reads by itself"] = mine.handed("canvas")[0] == handed and mine.turn() is False and since() == []

        # 6. A window closed without signing in keeps nothing new, and the driven browser loads no page of the school but its list address.
        said, _, _ = sign_in(signed=False)
        rows = since()
        checks["a window closed without signing in: one question, and still signed out"] = said == ("signed_out", "", False) and [row["path"] for row in rows if row["path"] != ICON] == [LISTS[0], LISTS[0]]

        # 7. Signed in again in the window: it reads again.
        said, _, _ = sign_in()
        since()
        checks["signed in again in the window, it reads again"] = said == ("read", "", True) and mine.status()["state"] == "read"

        # 8. The school asks whether a person is there: it stops, and is asked nothing more until the user asks.
        school.ask("/__person/on")
        mine.want(read=True)
        mine.turn()
        rows = since()
        checks["asked to prove a person is there, it stops at once and never answers"] = mine.status()["state"] == "stopped" and [row["path"] for row in rows if row["path"] != ICON] == [LISTS[0], LISTS[0]] and mine.turn() is False
        school.ask("/__person/off")

        # 9. Everything the school was ever asked by a driven browser: only its list addresses, the one file's own address, and the icon.
        every = school.agents()
        driven = [row["path"] for row in every if "Headless" in row["agent"]]
        allowed = {*LISTS, "/api/v1/courses/1/files/5", "/files/5/download", ICON}
        checks["the driven browser never asked the school for a page: no front page, no sign-in page"] = bool(driven) and set(driven) <= allowed
        checks["the window, and only the window, loaded the school's front page"] = all("Headless" not in row["agent"] for row in every if row["path"] == "/")

        # 10. Removed: the profile, where the sign-in was, and what was read are gone.
        mine.remove()
        checks["removing it deletes the browser's own folder, and the sign-in with it"] = not (folder / "own").exists()
    finally:
        try:
            mine.remove()
        except Exception:
            pass
        shutil.rmtree(folder, ignore_errors=True)
    return checks


def main() -> int:
    if sys.platform != "win32":
        print("Noir's own browser works on Windows for now.")
        return 0
    found = own._installed()
    if not found:
        print("Neither Chrome nor Edge is on this computer: nothing was played.")
        return 0
    out = {"played": "the real OwnBrowser and its pipe, in each browser found, on throwaway profiles against the made-up school of school.js", "browsers": {}}
    for name, exe in found:
        school = School()
        try:
            out["browsers"][name] = play(name, exe, school)
        except Exception as trouble:  # said, with how far it got: a play that stops part-way is not one that held
            out["browsers"][name] = {"stopped": repr(trouble)[:400]}
        finally:
            school.close()
    out["holds"] = all(one and "stopped" not in one and all(one.values()) for one in out["browsers"].values())
    (HERE / "real_browser.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for name, checks in out["browsers"].items():
        for what, holds in checks.items():
            print(f"{name}: {'holds' if holds is True else 'DOES NOT HOLD' if holds is False else holds} · {what}")
    return 0 if out["holds"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
