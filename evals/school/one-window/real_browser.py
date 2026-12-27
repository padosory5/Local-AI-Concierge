"""Signing in again opens one window (26 December 2026), played with the real Chrome and Edge against a made-up school.

The user pressed Sign in again and a dozen windows opened. Chrome had begun to keep the tabs it has open in a second
folder, `Sessions_Encrypted`, beside the `Sessions` Noir cleared. Google switches that on from its own side, for a browser
that has been online, which no earlier play's browser had been: each reaches only the made-up school. So every reading left
its page behind and the next start opened them all again, in the browser with no window too.

Each play is one throwaway profile: sign in, READINGS readings, signed out at the school, then Sign in again and its windows
counted. Three ways, in each browser, with that storage switched on by its name (so nothing here needs the internet):

    before   as it was: only `Sessions` cleared, and nothing closed
    fixed    as it is now
    guard    as if a browser moved its tabs once more: only `Sessions` cleared, but every page not Noir's own is closed

and `online`: Chrome as it is now, with the internet as a real browser has it, so Google's own switch is what turns it on.
Edge is not played online, since it may sign itself in with the computer's own account. Last, the whole play of
evals/school/grades/real_browser.py again, on the code as it is now.

Nothing here is the user's: throwaway profiles in a temporary folder, windows off the screen's edge, the made-up school of
evals/school/own-browser/school.js. The plays run at the same time.

    python evals/school/one-window/real_browser.py      # writes real_browser.json beside it
"""

from __future__ import annotations

import ctypes
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

from concierge.browser import own  # noqa: E402

READINGS = 6
STORED_TWICE = "--enable-features=EncryptSessionStorage:stage/write_both_read_prefer_encrypted"


def script(path: str):
    spec = importlib.util.spec_from_file_location(path.replace("/", "_").replace("-", "_")[:-3], REPO / path)
    made = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(made)
    return made


plays = script("evals/school/own-browser/real_browser.py")


def windows(pid: int) -> list[str]:
    """The titles of one program's windows that can be seen."""
    user, found = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(window, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(window, ctypes.byref(owner))
        title = ctypes.create_unicode_buffer(200)
        if owner.value == pid and user.IsWindowVisible(window) and user.GetWindowTextW(window, title, 200):
            found.append(title.value)
        return True

    user.EnumWindows(each, 0)
    return found


def only_the_first_folder(profile) -> None:
    """How the tabs were forgotten until 26 December."""
    shutil.rmtree(Path(profile) / "Default" / "Sessions", ignore_errors=True)


def play(name: str, way: str) -> dict:
    if way in ("before", "guard"):
        own.forget_tabs = only_the_first_folder
    if way == "before":
        own.Driven._only_mine = lambda self: None
    school, folder = plays.School(), Path(tempfile.mkdtemp(prefix="noir-one-window-"))
    switches = school.switches
    if way == "online":  # the made-up names lead to this computer, and every other name where it really leads
        switches = tuple(one.replace(", MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "") for one in switches)
        assert not any("NOTFOUND" in one for one in switches)
    else:
        switches = (*switches, STORED_TWICE)
    starter = own.Chromium(switches=switches)
    starter.find = lambda: (name, dict(own._installed())[name])
    opened = []  # for each start with no window: the pages it had open beside Noir's own
    real = own.Driven.send

    def send(self, method, params=None, session=""):
        """Counted as soon as Noir has opened its page, and never before: a first try waited a moment ahead of that, and Noir's
        page then became one more tab of the first window, where in the app it is a window of its own."""
        if method == "Target.attachToTarget":
            opened.append([one["url"].replace(school.site, "") for one in self._line.send("Target.getTargets")["targetInfos"] if one["type"] == "page" and one["targetId"] != params["targetId"]])
        return real(self, method, params, session)

    own.Driven.send = send
    mine = own.OwnBrowser(folder / "own", starter=starter)

    def sign_in(wait: float, signed: bool):
        said, over = [], threading.Event()
        if signed:
            school.ask("/__arm")
        assert mine.sign_in(school.site, lambda *told: (said.append(told), over.set()))["ok"]
        plays.until(lambda: mine._window is not None and windows(mine._window.pid), what="the sign-in window never came")
        time.sleep(wait)
        seen = windows(mine._window.pid)
        while mine._window is not None and windows(mine._window.pid):
            plays.close_as_a_person_does(mine._window.pid)
            time.sleep(0.3)
        assert over.wait(60), "nothing was said after the window closed"
        return said[0][0], seen

    try:
        first, _ = sign_in(22 if way == "online" else 2, True)  # online: long enough for a new browser to be told what is switched on
        states = []
        for _ in range(READINGS):
            mine.want(read=True)
            mine.turn()
            states.append(mine.status()["state"])
        stored = sorted(one.name for one in (mine._profile(name) / "Default").glob("Sessions*"))
        front_page = sum(1 for row in school.agents() if row["path"] == "/" and "Headless" in row["agent"])
        school.ask("/__end")
        mine.want(read=True)
        mine.turn()
        out = mine.status()["state"]
        again, seen = sign_in(3, True)
        return {"browser": name, "way": way, "tabs_kept_in": stored, "signed_in": first, "readings": states, "signed_out": out,
                "other_pages_open_at_each_start": [len(one) for one in opened], "front_page_loaded_with_no_window": front_page, "windows_at_sign_in_again": len(seen), "titles": seen, "signed_in_again": again}
    finally:
        mine.remove()
        school.close()
        shutil.rmtree(folder, ignore_errors=True)


def whole(name: str) -> dict:
    """The last play of the readers in real browsers, on the code as it is now."""
    last = script("evals/school/grades/real_browser.py")
    school = last.School()
    try:
        return {"browser": name, "way": "whole", "checks": last.play(name, dict(own._installed())[name], school)}
    finally:
        school.close()


def main() -> int:
    if len(sys.argv) == 3:
        print(json.dumps((whole if sys.argv[2] == "whole" else lambda name: play(name, sys.argv[2]))(sys.argv[1])))
        return 0
    jobs = [(name, way) for name in dict(own._installed()) for way in ("before", "fixed", "guard", "whole")] + [("Chrome", "online")]
    began = time.time()
    started = [(job, subprocess.Popen([sys.executable, __file__, *job], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")) for job in jobs]
    rows = []
    for job, proc in started:
        said, trouble = proc.communicate(timeout=150)
        rows.append(json.loads(said.strip().splitlines()[-1]) if proc.returncode == 0 else {"browser": job[0], "way": job[1], "failed": trouble[-600:]})
    checks = {}
    for row in rows:
        what = f"{row['browser']}, {row['way']}"
        if "failed" in row:
            checks[f"{what}: it was played"] = False
        elif row["way"] == "whole":
            checks.update({f"{what}: {check}": held for check, held in row["checks"].items()})
        elif row["way"] == "before":
            checks[f"{what}: the fault shows, pages pile up at every start and Sign in again opens several windows"] = row["windows_at_sign_in_again"] > 1 and row["other_pages_open_at_each_start"][-2] > READINGS
        else:
            checks[f"{what}: the browser did keep its tabs in the second folder"] = "Sessions_Encrypted" in row["tabs_kept_in"]
            checks[f"{what}: the sign-in lasts from one start to the next"] = row["signed_in"] == "read" and set(row["readings"]) == {"read"} and row["signed_out"] == "signed_out" and row["signed_in_again"] == "read"
            if row["way"] == "guard":  # the last start comes right after the user's own window, so it has that window's pages too
                checks[f"{what}: pages never pile up"] = max(row["other_pages_open_at_each_start"][:-1]) <= 4 and row["windows_at_sign_in_again"] <= 2
            else:
                checks[f"{what}: each start opens its own blank page and nothing else"] = set(row["other_pages_open_at_each_start"]) == {1} and row["front_page_loaded_with_no_window"] == 0
                checks[f"{what}: Sign in again opens one window"] = row["windows_at_sign_in_again"] == 1
    out = {"played": "the real OwnBrowser in real browsers on throwaway profiles, against the made-up school", "browsers": {name: Path(exe).parent.name and sorted(one.name for one in Path(exe).parent.glob("[0-9]*"))[-1] for name, exe in own._installed()},
           "seconds": round(time.time() - began), "held": sum(checks.values()), "of": len(checks), "checks": checks, "rows": rows}
    (HERE / "real_browser.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for row in rows:
        print(row["browser"], row["way"], {key: row[key] for key in ("other_pages_open_at_each_start", "front_page_loaded_with_no_window", "windows_at_sign_in_again") if key in row} or row.get("failed") or f"{sum(row['checks'].values())} of {len(row['checks'])}")
    print(f"{out['held']} of {out['of']} hold in {out['seconds']} s; not: {[one for one, held in checks.items() if not held]}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
