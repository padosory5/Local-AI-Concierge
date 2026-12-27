"""Noir by the clock: the window is closed and Noir goes on (24 December 2026).

Work is posted when nobody is looking. For Noir to say so it has to be running, so the window can be
closed to an icon by the clock: the places go on being read as they are while the window is open, and
Windows shows a notice when work or a grade is posted, or a draft the user started has ended. Nothing is
drafted from here: the user chose "Always ask me first", so a notice opens Noir and the press is theirs.

It is asked about, once, the first time the window is closed with a place connected; until then, and
after a no, closing the window ends Noir as it always did. The answer is `keep` in `background.json`.
Starting with Windows is a second switch, off until it is turned on, and goes off with the first.

What touches Windows is `Desk`, so a test brings a stand-in and nothing of the computer's is touched.
Only a close by the user is ever held back: Windows shutting down, or signing out, closes Noir.
"""

from __future__ import annotations

import json
import sys
import threading
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from ... import notices
from ...browser.host import read_json, write_whole

FILE_NAME = "background.json"
STARTER = "start-noir.pyw"
NAME = "Noir"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"  # what Windows starts as this user signs in
APP_KEY = r"Software\Classes\AppUserModelId"  # the name Windows puts on a program's notices
QUIET = "--quiet"  # started with Windows: by the clock, with no window until it is asked for
HOME = "home"  # where a notice about several things leads
CLICKED = 0x405  # NIN_BALLOONUSERCLICK: the user pressed the notice itself
NOT_HERE = "Noir can stay by the clock on Windows for now."
NOT_KEPT = "Windows didn't let Noir set that. Nothing was changed."
# What Windows runs as the user signs in: Noir from where it is now, with no console window.
START = '''import os, sys
os.chdir({root!r})
sys.path.insert(0, {root!r})
from concierge.ui.workspace import run
sys.exit(run(["{quiet}"]))
'''


class Desk:
    """The few things here that are Windows' own."""

    here = sys.platform == "win32"

    def __init__(self, app_id: str):
        self._app_id = app_id
        self._icon = None
        self._pressed: Callable[[], None] = lambda: None

    # ---------------------------------------------------------------- the icon and its notices

    def icon(self, open_: Callable[[], None], leave: Callable[[], None], pressed: Callable[[], None]) -> None:
        """The icon by the clock: a click opens Noir, a right click has Quit. A press on a notice is `pressed`."""
        if self._icon is not None:
            return
        import pystray

        from ..tray import tray_picture

        class Icon(pystray.Icon):
            def _on_notify(self, wparam, lparam):
                if lparam == CLICKED:
                    return pressed()
                return super()._on_notify(wparam, lparam)

        self._icon = Icon("Noir", tray_picture(), "Noir", pystray.Menu(
            pystray.MenuItem("Open Noir", lambda _icon, _item: open_(), default=True), pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit Noir", lambda _icon, _item: leave())))
        self._icon.run_detached()

    def notify(self, title: str, text: str) -> None:
        if self._icon is not None:
            self._icon.notify(text, title)

    def no_icon(self) -> None:
        icon, self._icon = self._icon, None
        if icon is not None:
            icon.stop()

    # ---------------------------------------------------------------- the window

    def in_front(self, window) -> bool:
        import ctypes

        return ctypes.windll.user32.GetForegroundWindow() == window.native.Handle.ToInt64()

    def show(self, window) -> None:
        import ctypes

        window.show()
        handle = ctypes.c_void_p(window.native.Handle.ToInt64())
        if ctypes.windll.user32.IsIconic(handle):  # restored only if minimized: a maximized window would come back smaller
            window.restore()
        ctypes.windll.user32.SetForegroundWindow(handle)

    def hold(self, window, closing: Callable[[bool], bool]) -> None:
        """`closing(by_user)` is asked at every close, and holds the window open with a yes. The window
        library says only that a window is closing, never why, so Windows' own form is asked."""
        def asked(_sender, args):
            if closing(str(args.CloseReason) == "UserClosing"):
                args.Cancel = True

        window.native.FormClosing += asked

    # ---------------------------------------------------------------- what Windows keeps

    def read(self, key: str, name: str) -> str:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
                return str(winreg.QueryValueEx(handle, name)[0])
        except OSError:
            return ""

    def write(self, key: str, name: str, value: str) -> None:
        import winreg

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as handle:
            winreg.SetValueEx(handle, name, 0, winreg.REG_SZ, value)

    def erase(self, key: str, name: str) -> None:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
                winreg.DeleteValue(handle, name)
        except OSError:
            pass


class Doorbell:
    """How a second start of Noir asks the first for its window, which may be hidden: a named event of
    Windows' own, heard by the copy that is running. The window library's hidden window can only be shown
    from inside that copy."""

    def __init__(self, name: str):
        self._name, self._handle = f"Local\\{name}.Bell", None  # a name of its own: Windows has one for one thing, and the guard (first_workspace) has the other

    def _kernel(self):
        import ctypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateEventW.restype = kernel.OpenEventW.restype = ctypes.c_void_p
        kernel.CreateEventW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_wchar_p]
        kernel.OpenEventW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
        for call in (kernel.SetEvent, kernel.CloseHandle):
            call.argtypes = [ctypes.c_void_p]
        kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        return kernel

    def listen(self, heard: Callable[[], None]) -> None:
        kernel = self._kernel()
        self._handle = kernel.CreateEventW(None, 0, 0, self._name)
        if not self._handle:
            return

        def wait():
            while kernel.WaitForSingleObject(self._handle, 0xFFFFFFFF) == 0:
                try:
                    heard()
                except Exception:
                    pass  # a window that is closing

        threading.Thread(target=wait, name="noir-doorbell", daemon=True).start()

    def ring(self) -> bool:
        """Whether a running copy heard it."""
        kernel = self._kernel()
        handle = kernel.OpenEventW(0x0002, 0, self._name)  # EVENT_MODIFY_STATE
        if not handle:
            return False
        import ctypes

        ctypes.windll.user32.AllowSetForegroundWindow(0xFFFFFFFF)  # the copy that answers may come to the front
        rung = bool(kernel.SetEvent(handle))
        kernel.CloseHandle(handle)
        return rung


class Background:
    def __init__(self, folder: Path, desk, app_id: str, page: Callable[[str], object] = lambda script: None, worth: Callable[[], bool] = lambda: True,
                 root: Path | None = None, python: str | None = None, now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)):
        self._folder, self._desk, self._app_id, self._page, self._worth, self._now = folder, desk, app_id, page, worth, now
        self._root = Path(root or Path(__file__).resolve().parents[3])
        self._python = python or sys.executable
        self._window = None
        self._lock = threading.RLock()
        self._leaving = False
        self._asked = False  # the question is on the page: a second close is its own answer, for this once
        self._open = ""  # what the last notice was about
        self._notices = notices.Notices(folder / notices.FILE_NAME)

    # ---------------------------------------------------------------- the switches

    @property
    def keep(self) -> bool | None:
        """Whether closing the window leaves Noir by the clock; None until the user has said."""
        kept = read_json(self._folder / FILE_NAME, {}).get("keep")
        return kept if isinstance(kept, bool) and self._desk.here else None

    def _command(self) -> str:
        python = Path(self._python)
        quiet = python.with_name("pythonw.exe")  # the one that opens no console window
        return f'"{quiet if quiet.exists() else python}" "{self._folder / STARTER}"'

    def _start(self) -> str:
        return START.format(root=str(self._root), quiet=QUIET)

    def _starts(self) -> bool:
        """Whether Windows starts this very Noir: its entry, and the file that names the folder Noir is in now."""
        if not self.keep or self._desk.read(RUN_KEY, NAME) != self._command():
            return False
        try:
            return (self._folder / STARTER).read_text(encoding="utf-8") == self._start()
        except (OSError, ValueError):
            return False

    def told(self) -> dict:
        """For Settings: whether this computer has it, and how the two switches stand."""
        if not self._desk.here:
            return {"here": False, "why": NOT_HERE, "keep": False, "starts": False}
        return {"here": True, "why": "", "keep": self.keep, "starts": self._starts()}

    def choose(self, keep: bool | None = None, starts: bool | None = None) -> dict:
        """The user turned a switch. Starting with Windows means nothing without staying by the clock, so it goes with it."""
        if not self._desk.here:
            return {"ok": False, **self.told()}
        with self._lock:
            try:
                if keep is not None:
                    write_whole(self._folder / FILE_NAME, json.dumps({"keep": bool(keep)}))
                    if keep:
                        self._desk.write(rf"{APP_KEY}\{self._app_id}", "DisplayName", NAME)
                    else:
                        self._desk.erase(rf"{APP_KEY}\{self._app_id}", "DisplayName")
                        starts = False
                if starts is not None:
                    if starts and self.keep:
                        write_whole(self._folder / STARTER, self._start())
                        self._desk.write(RUN_KEY, NAME, self._command())
                    elif not starts:
                        self._desk.erase(RUN_KEY, NAME)
                        (self._folder / STARTER).unlink(missing_ok=True)
            except OSError:
                return {"ok": False, **self.told(), "why": NOT_KEPT}
            self._icon()
        return {"ok": True, **self.told()}

    # ---------------------------------------------------------------- the window

    def take(self, window) -> None:
        """This is the window: its closes are asked about here from now on."""
        self._window = window
        if self._desk.here:
            if self.keep and self._desk.read(RUN_KEY, NAME) == self._command() and not self._starts():
                try:
                    write_whole(self._folder / STARTER, self._start())  # Noir's folder was moved since it was switched on: it is started from where it is
                except OSError:
                    pass  # Settings then says it is off
            self._desk.hold(window, self.closing)
            self._icon()

    def _icon(self) -> None:
        if self.keep and not self._leaving:
            self._desk.icon(self.open, self.leave, self._pressed)
        else:
            self._desk.no_icon()

    def closing(self, by_user: bool) -> bool:
        """The window is about to close. True keeps it from closing: it is hidden, or the page asks. It is
        called on the window's own thread, which must not wait on what it sets going."""
        if self._leaving or not by_user or self._window is None:
            return False
        if self.keep:
            self._soon(self._window.hide)
            return True
        if self.keep is None and not self._asked and self._worth():
            self._asked = True
            self._soon(self._ask)
            return True
        return False

    @staticmethod
    def _soon(run: Callable[[], object]) -> None:
        threading.Thread(target=run, name="noir-window", daemon=True).start()

    def _ask(self) -> None:
        try:
            asked = self._page("window.noir.app.closing()") is True
        except Exception:
            asked = False
        if not asked:  # a page that can't ask must not hold the window open
            self.leave()

    def answer(self, keep: bool) -> dict:
        """What the user said to that question. A no ends Noir, as closing the window did before."""
        told = self.choose(keep=bool(keep))
        if keep and told["ok"]:
            self._soon(self._window.hide)
        elif not keep:
            self._soon(self.leave)
        return told

    def open(self, target: str = "") -> None:
        """Bring the window back, at what a notice was about where there is one."""
        if self._window is None:
            return
        self._desk.show(self._window)
        try:
            # Drawn anew at least: closed for a night, it still said yesterday's "today".
            self._page(f"window.noir.app.noticed({json.dumps(target)})" if target else "window.noir.app.render()")
        except Exception:
            pass  # a page still loading: it opens on Home by itself

    def _pressed(self) -> None:
        self.open(self._open or HOME)

    def leave(self) -> None:
        """Quit: the window goes, and the program ends with it."""
        self._leaving = True
        self._desk.no_icon()
        if self._window is not None:
            self._window.destroy()

    def stop(self) -> None:
        self._leaving = True
        self._desk.no_icon()

    # ---------------------------------------------------------------- notices

    def _say(self, notice: dict | None) -> None:
        """One notice, unless the window is in front of the user, where the page says the same."""
        if not notice or not self.keep or self._leaving or self._window is None:
            return
        try:
            if self._desk.in_front(self._window):
                return
            self._open = notice["open"]
            self._desk.notify(notice["title"], notice["text"])
        except Exception:
            pass  # a notice is never worth failing over

    def said(self, notice: dict) -> None:
        """Something the app's side has to tell that is no news of a place: work the user handed in has arrived there."""
        self._say(notice)

    def heard(self, listing: dict) -> None:
        """The places were read again with nobody asking: what is new since is said, once."""
        self._say(notices.words(self._notices.fresh(listing, self._now()), self._now()))

    def ended(self, title: str, how: str, thing: str) -> None:
        """A draft the user started has ended."""
        self._say(notices.of_draft(title, how, thing))
