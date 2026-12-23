"""The helper in the user's own browser, from Noir's side (the plan of 22 December 2026, step 2).

A school that signs in through Google can't be signed in to inside an app, and one that keeps access
tokens from students leaves nothing for a program to read with. The user's own browser is signed in
already. So a small extension there, the helper (`extension/`), reads the school's site with that
sign-in and hands what it read to Noir through the browser's own channel for programs on the computer
(`host.py`). Noir never sees a password or a sign-in, opens no door on the computer, and reaches the
school with nothing of its own.

This module is what Noir does about it:
- `set_up` names the small program to the browsers (Chrome, Edge and Brave), for this user only, so
  they will start it for the helper. The user then loads the helper from its folder by hand.
- `status` says whether the helper is there and how each site it reads stands, from what it wrote.
- `handed` is the newest reading of one kind of site, with the files fetched for it.
- `want` writes what Noir asks of the helper: read now, or fetch a file of a course. Numbers only.

Nothing here reads a site or touches a browser's own files. Naming the program to the browsers is
Windows' registry for the user, which is where they look; on other systems this is not built yet and
says so.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .host import EXTENSION_ID, ORIGIN, read_json, site_dir, write_whole

HOST_NAME = "com.noiragents.helper"
FOLDER = "school"  # in the app's own folder
SHIPPED = "0.2.0"  # the helper this Noir comes with; an older one that says hello is asked to be loaded again
SEEN_SECONDS = 75  # how long after its last word the helper still counts as there
MAX_WANTED = 20
BROWSERS = (("Chrome", r"Software\Google\Chrome\NativeMessagingHosts"), ("Edge", r"Software\Microsoft\Edge\NativeMessagingHosts"),
            ("Brave", r"Software\BraveSoftware\Brave-Browser\NativeMessagingHosts"))

NOT_HERE_YET = "The browser helper works on Windows for now."
NOT_SET_UP = "Noir couldn't set the helper up on this computer. Nothing was changed."
# What the user does, once, in the browser. In the engine's words, so a page names no browser.
STEPS = ("Open your browser's extensions page: type chrome://extensions in the address bar (edge://extensions in Edge, brave://extensions in Brave).",
         "Switch on Developer mode there, at the top right (in Edge, at the left).",
         "Press Load unpacked and choose the helper's folder, shown below.",
         "Open Canvas in that browser, press the helper's button in the toolbar (under the puzzle piece), and press Let Noir read this site. The browser then asks you itself.")
STATES = {"read": "Read", "reading": "Reading now", "signed_out": "Signed out there: open the site in your browser and sign in",
          "not_it": "Answered, but not the way the site should", "stopped": "The site turned the helper away. It asks nothing more until you press Read now in the helper",
          "slow": "The site asked for fewer requests. The helper waits before it reads again", "unreached": "The site couldn't be reached", "waiting": "Allowed, not read yet"}


def extension_dir() -> Path:
    """The helper's own folder, which the user loads into the browser."""
    return Path(__file__).resolve().parent / "extension"


class Registry:
    """Where browsers on Windows look for the programs an extension may talk to: the user's own part of the registry."""

    def set(self, key: str, value: str) -> None:
        if sys.platform == "win32":
            import winreg

            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as handle:
                winreg.SetValueEx(handle, "", 0, winreg.REG_SZ, value)

    def get(self, key: str) -> str:
        if sys.platform == "win32":
            import winreg

            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
                    return str(winreg.QueryValueEx(handle, "")[0])
            except OSError:
                return ""
        return ""

    def delete(self, key: str) -> None:
        if sys.platform == "win32":
            import winreg

            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
            except OSError:
                pass


class MemoryRegistry:
    """A stand-in for tests and plays: nothing of the computer's is touched."""

    def __init__(self):
        self.kept: dict[str, str] = {}

    def set(self, key: str, value: str) -> None:
        self.kept[key] = value

    def get(self, key: str) -> str:
        return self.kept.get(key, "")

    def delete(self, key: str) -> None:
        self.kept.pop(key, None)


def _utc() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(when: datetime) -> str:
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Helper:
    def __init__(self, folder: Path, registry=None, now=None, here: bool | None = None, python: str | None = None):
        self.folder = Path(folder)
        self._registry = registry or Registry()
        self._now = now or _utc
        self._here = sys.platform == "win32" if here is None else here
        self._python = python or sys.executable
        self.practice = False

    # -- naming the small program to the browsers

    def _manifest(self) -> Path:
        return self.folder / "host.json"

    def is_set_up(self) -> bool:
        return self._manifest().is_file() and any(self._registry.get(f"{key}\\{HOST_NAME}") == str(self._manifest()) for _, key in BROWSERS)

    def set_up(self) -> dict:
        """Name the small program to Chrome, Edge and Brave, for this user. Done again, it changes nothing."""
        if not self._here:
            return {"ok": False, "why": NOT_HERE_YET}
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            starter = self.folder / "host.bat"
            root = Path(__file__).resolve().parent.parent.parent  # where the `concierge` package is, so the program can be found
            # The browser adds who is asking after what stands here: the folder is said first, so the program knows where Noir keeps things.
            starter.write_text(f'@echo off\r\ncd /d "{root}"\r\n"{self._python}" -m concierge.browser.host "{self.folder}" %*\r\n', encoding="utf-8")
            self._manifest().write_text(json.dumps({"name": HOST_NAME, "description": "Hands Noir what its browser helper read.", "path": str(starter), "type": "stdio",
                                                    "allowed_origins": [ORIGIN]}, indent=1), encoding="utf-8")
            for _, key in BROWSERS:
                self._registry.set(f"{key}\\{HOST_NAME}", str(self._manifest()))
        except OSError:
            return {"ok": False, "why": NOT_SET_UP}
        return {"ok": True}

    def remove(self) -> None:
        """Take the program's name back from the browsers and forget what was read. Files it fetched stay: they are the user's material."""
        for _, key in BROWSERS:
            try:
                self._registry.delete(f"{key}\\{HOST_NAME}")
            except OSError:
                pass
        for path in [self._manifest(), self.folder / "host.bat", self.folder / "status.json", self.folder / "orders.json", *self.folder.glob("sites/*/read.json")]:
            try:
                path.unlink()
            except OSError:
                pass

    # -- what the helper wrote

    def status(self) -> dict:
        told = read_json(self.folder / "status.json", {})
        seen = told.get("seen") if isinstance(told.get("seen"), str) else ""
        try:
            there = bool(seen) and (self._now() - datetime.fromisoformat(seen.replace("Z", "+00:00"))).total_seconds() < SEEN_SECONDS
        except ValueError:
            there = False
        version = told.get("version") if isinstance(told.get("version"), str) else ""
        sites = []
        for one in told.get("sites") if isinstance(told.get("sites"), list) else []:
            if isinstance(one, dict) and isinstance(one.get("site"), str):
                state = one.get("state") if one.get("state") in STATES else "waiting"
                sites.append({"host": one["site"].split("://", 1)[-1], "kind": one.get("kind") if isinstance(one.get("kind"), str) else "", "state": state, "says": STATES[state],
                              "at": one.get("at") if isinstance(one.get("at"), str) else "", "why": one.get("why") if isinstance(one.get("why"), str) else ""})
        return {"here": self._here, "set_up": self.is_set_up(), "folder": str(extension_dir()), "steps": list(STEPS), "there": there, "seen": seen, "version": version,
                "old": bool(version) and _older(version, SHIPPED), "paused": told.get("paused") is True, "sites": sites}

    def handed(self, kind: str) -> tuple[dict | None, dict]:
        """The newest reading of one kind of site, and the files fetched for it with where each is kept."""
        best, where = None, None
        for path in self.folder.glob("sites/*/read.json"):
            told = read_json(path, {})
            if told.get("kind") == kind and isinstance(told.get("read"), str) and (best is None or told["read"] > best["read"]):
                best, where = told, path.parent
        if best is None:
            return None, {}
        files = {}
        for name, one in read_json(where / "files.json", {}).items():
            if isinstance(one, dict) and isinstance(one.get("path"), str):
                kept = (where / one["path"]).resolve()
                # Only a file inside that site's own folder: an index changed by hand can't name another.
                if where.resolve() in kept.parents and kept.is_file():
                    files[name] = {**one, "path": str(kept)}
            elif isinstance(one, dict) and one.get("failed"):
                files[name] = one
        return best, files

    def changed(self) -> tuple:
        """Something that differs whenever the helper wrote a reading or a file: looked at often, since it costs nothing."""
        marks = []
        for path in sorted(self.folder.glob("sites/*/*.json")):
            try:
                marks.append((path.name, path.parent.name, path.stat().st_mtime_ns))
            except OSError:
                pass
        return tuple(marks)

    # -- what Noir asks of it

    def want(self, read: bool = False, files=()) -> None:
        """Ask the helper to read now, or to fetch files: each {"site", "course", "file"}, the course and file by their numbers."""
        asked = read_json(self.folder / "orders.json", {})
        kept = [one for one in asked.get("files", []) if isinstance(one, dict)] if isinstance(asked.get("files"), list) else []
        for one in files:
            mine = {"site": str(one.get("site", "")), "course": str(one.get("course", "")), "file": str(one.get("file", ""))}
            if mine["course"].isdigit() and mine["file"].isdigit() and mine not in kept:
                kept.append(mine)
        # What was fetched, or couldn't be, is asked for no more.
        kept = [one for one in kept if f"{one.get('course')}/{one.get('file')}" not in read_json(self.folder / "sites" / site_dir(str(one.get("site", ""))) / "files.json", {})]
        count = asked.get("read") if isinstance(asked.get("read"), int) and not isinstance(asked.get("read"), bool) else 0
        try:
            write_whole(self.folder / "orders.json", json.dumps({"read": count + (1 if read else 0), "files": kept[-MAX_WANTED:], "at": _stamp(self._now())}))
        except OSError:
            pass  # asked again at the next reading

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


def _older(version: str, than: str) -> bool:
    numbers = lambda text: tuple(int(part) for part in text.split(".")[:3] if part.isdigit())  # noqa: E731
    return numbers(version) < numbers(than)


class PracticeHelper:
    """A practice run's helper: made up, there at once, and nothing of the computer's is touched."""

    practice = True

    def __init__(self, now=None):
        self._now = now or _utc
        self.folder = None

    def is_set_up(self) -> bool:
        return True

    def set_up(self) -> dict:
        return {"ok": True}

    def remove(self) -> None:
        pass

    def status(self) -> dict:
        return {"here": True, "set_up": True, "folder": str(extension_dir()), "steps": list(STEPS), "there": True, "seen": _stamp(self._now()), "version": SHIPPED, "old": False, "paused": False,
                "sites": [{"host": "canvas.practice.example", "kind": "canvas", "state": "read", "says": STATES["read"], "at": _stamp(self._now()), "why": ""}]}

    def handed(self, kind: str) -> tuple[dict | None, dict]:
        return None, {}  # a practice run's reading is the place's own made-up one (Connection.practice_handed)

    def changed(self) -> tuple:
        return ()

    def want(self, read: bool = False, files=()) -> None:
        pass

    def again(self, site: str, course: str, file: str) -> None:
        pass


__all__ = ["EXTENSION_ID", "ORIGIN", "HOST_NAME", "FOLDER", "SHIPPED", "BROWSERS", "STEPS", "Helper", "PracticeHelper", "Registry", "MemoryRegistry", "extension_dir"]
