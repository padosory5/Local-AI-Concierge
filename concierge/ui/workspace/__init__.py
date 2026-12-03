"""The workspace: a new main window being tried, apart from the window the app has now.

A dashboard first, then Spaces: places where agents, tasks, resources and outputs are
laid out as blocks, with one panel at the right for whatever is selected. What the user
makes here (Spaces, agents, tasks, how a Space is laid out) is real and is kept
(saved.py). Starting a task hands it to the engine (concierge/execution.py), which does
it with the built-in model and tells the page each thing that really happens; the page
draws that and makes nothing up, so a status only ever says what is so. It loads none of
the pages in ../web and none of window.py, and hooks no keys.

    python -m concierge.ui.workspace              open the window
    python -m concierge.ui.workspace --practice   keep nothing: what is made is gone when it closes
    python -m concierge.ui.workspace --check      open nothing; say whether the page has all it asks for
    python -m concierge.ui.workspace --debug      with the page's developer tools
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

from .saved import SavedWorkspace, saved_path

PAGES = Path(__file__).parent / "web"
PAGE = "index.html"
# Made-up documents that come with the app, for a first task to read. Each says in its
# second line that it is made up.
SAMPLES = Path(__file__).parent / "samples"
# Never "Noir" alone: starting the app a second time brings forward the window of that name.
WORKSPACE_TITLE = "Noir workspace"
# A taskbar button of its own, so it can be open beside the app.
WORKSPACE_APP_ID = "NoirAgents.Noir.Workspace"
# The page's own background, shown before it loads and given to the title bar so they read as one.
PAGE_COLOUR = "#111315"
OPEN_SHARE = 0.9  # of the screen when it opens, as the app's window does
SMALLEST = (640, 560)  # half of a small screen, for working side by side


def missing(page: str = PAGE) -> list[str]:
    """What the page asks for that isn't beside it. It must work with no internet, so an
    address on the internet counts as missing too."""
    if not (PAGES / page).is_file():
        return [page]
    asked = re.findall(r'(?:src|href)="([^"#]+)"', (PAGES / page).read_text(encoding="utf-8"))
    for sheet in [name for name in asked if name.endswith(".css") and (PAGES / name).is_file()]:
        inside = re.findall(r'url\("([^"]+)"\)', (PAGES / sheet).read_text(encoding="utf-8"))
        asked += [(Path(sheet).parent / name).as_posix() for name in inside if not name.startswith("data:")]
    gone = {name for name in asked if "//" in name or not (PAGES / name).is_file()}
    if page == PAGE and not any(SAMPLES.glob("*/*.txt")):  # a starter's first task reads these
        gone.add("samples")
    return sorted(gone)


def open_size(work: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """Where the window opens on a screen's work area (x, y, width, height): most of it,
    in the middle, and never smaller than the window can be."""
    x, y, width, height = work
    wide = min(width, max(round(width * OPEN_SHARE), SMALLEST[0]))
    tall = min(height, max(round(height * OPEN_SHARE), SMALLEST[1]))
    return x + (width - wide) // 2, y + (height - tall) // 2, wide, tall


NO_RUNTIME = "This is a practice run: no model is used, so tasks can't be started."


class Bridge:
    """What the page can ask of this side. It is little on purpose: keep the workspace,
    let the user point at a folder or a file of their own, and hand a task to the engine."""

    def __init__(self, saved: SavedWorkspace, runtime=None):
        self._saved = saved
        self._runtime = runtime  # concierge.execution.Runtime, or None in a practice run
        self._window = None

    def _tell(self, event: dict) -> None:
        """What the engine says happened, passed to the page as it is."""
        if self._window is not None:
            self._window.evaluate_js(f"window.noir.store.heard({json.dumps(event)})")

    def runtime(self) -> dict:
        """Whether a task can be started, and why not, in words for the user."""
        return self._runtime.state() if self._runtime else {"connected": False, "why": NO_RUNTIME, "model": ""}

    def start(self, brief: dict) -> dict:
        return self._runtime.start(brief) if self._runtime else {"ok": False, "why": NO_RUNTIME}

    def answer(self, run: str, yes: bool) -> None:
        if self._runtime:
            self._runtime.answer(run, yes)

    def stop(self, run: str) -> None:
        if self._runtime:
            self._runtime.stop(run)

    def load(self) -> dict:
        return {"text": self._saved.read(), "kept": self._saved.kept}

    def samples(self) -> str:
        """Where the sample documents that come with the app are on this computer."""
        return str(SAMPLES)

    def save(self, text: str) -> bool:
        return self._saved.write(text)

    def open_link(self, address: str) -> bool:
        """A source on the web, opened in the user's own browser. Only a web address is taken."""
        address = str(address or "").strip()
        if not re.match(r"https?://[^\s]+$", address, re.IGNORECASE):
            return False
        import webbrowser

        return bool(webbrowser.open(address))

    def open_file(self, place: str) -> bool:
        """A document a result came from, opened in the program the user has for it. Only a
        file that is there and of a kind Noir reads as a document: never a program."""
        from ...agents.files import SUPPORTED

        path = Path(str(place or "").strip())
        if not path.is_file() or path.suffix.lower() not in SUPPORTED - {".html", ".htm"}:  # a web page saved to disk can run scripts
            return False
        try:
            if sys.platform == "win32":
                import os

                os.startfile(str(path))  # noqa: S606 - a document, checked above
            else:
                import subprocess

                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])
        except OSError:
            return False
        return True

    def fit(self, briefs: list) -> list:
        """Whether each agent can do the task being written, and why: the engine's own
        answer, the one start() gives. It needs no model, so a practice run has it too."""
        from ...execution import fit

        return [fit(brief) for brief in briefs or [] if isinstance(brief, dict)]

    def describe(self, places: list) -> list:
        """What each place on this computer is, before it goes with a task: a folder, a file
        Noir can read, or neither, with the reason. Nothing in a file is kept: only whether
        its beginning is words."""
        from ...agents.files import SUPPORTED
        from ...attachments import IMAGE_TYPES

        told = []
        for place in places or []:
            path = Path(str(place or "").strip())
            one = {"path": str(path), "name": path.name or str(path), "kind": "", "ok": False, "why": ""}
            try:
                if path.is_dir():
                    one.update(kind="folder", ok=True)
                elif not path.is_file():
                    one["why"] = "It isn't there any more."
                elif path.suffix.lower() in IMAGE_TYPES:
                    one.update(kind="file", why="It is a picture, and agents can't read pictures from a task yet.")
                elif path.suffix.lower() in SUPPORTED:
                    one.update(kind="file", ok=True)
                else:
                    with path.open("rb") as file:
                        words = b"\0" not in file.read(4096)
                    one.update(kind="file", ok=words, why="" if words else "It is a kind of file Noir can't read words from.")
            except OSError:
                one["why"] = "It couldn't be opened."
            told.append(one)
        return told

    def pick_files(self) -> list:
        """The files the user chose, or none. Only their places are taken."""
        if self._window is None:
            return []
        import webview

        chosen = self._window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True)
        return [str(one) for one in chosen or []]

    def _dropped(self, event: dict) -> None:
        """Files or folders dropped on the window: their places are handed to the page,
        which shows them as material for a task. Nothing is read or attached by the drop."""
        files = ((event or {}).get("dataTransfer") or {}).get("files") or []
        places = [one.get("pywebviewFullPath") for one in files if one.get("pywebviewFullPath")]
        if places and self._window is not None:
            self._window.evaluate_js(f"window.noir.brief.dropped({json.dumps(self.describe(places))})")

    def pick(self, folder: bool = True) -> str:
        """The folder or file the user chose, or nothing. Only its place is taken: nothing in it is opened."""
        if self._window is None:
            return ""
        import webview

        chosen = self._window.create_file_dialog(webview.FileDialog.FOLDER if folder else webview.FileDialog.OPEN)
        return str(chosen[0]) if chosen else ""


def _work_area() -> tuple[int, int, int, int]:
    """The main screen without the taskbar."""
    import webview

    screens = webview.screens
    screen = next((s for s in screens if s.x == 0 and s.y == 0), screens[0])  # Windows puts the main one at 0, 0
    frame = getattr(screen, "frame", None)
    try:
        return int(frame.X), int(frame.Y), int(frame.Width), int(frame.Height)
    except AttributeError:  # not Windows: the whole screen
        return screen.x, screen.y, screen.width, screen.height


def _dress(window, colour: str):
    """The title bar takes the page's colour and the name in it disappears, so only the
    three window buttons float on the page. The frame stays Windows' own, or snapping to
    half the screen would stop working. The icon goes in a temporary folder."""

    def handler():
        if sys.platform != "win32":
            return
        import ctypes
        from ctypes import wintypes

        red, green, blue = (int(colour[at:at + 2], 16) for at in (1, 3, 5))
        ink = blue << 16 | green << 8 | red  # Windows counts a colour as blue, green, red
        hwnd = window.native.Handle.ToInt32()
        for attribute, value in ((20, 1), (34, ink), (35, ink), (36, ink)):  # dark, border, bar, the name in it
            setting = ctypes.c_int(value)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(setting), ctypes.sizeof(setting))
        try:  # the app's own mark for the taskbar, and none in the title bar
            from PIL import Image

            from ..tray import tray_picture

            folder = Path(tempfile.mkdtemp(prefix="noir-workspace-"))
            tray_picture().save(folder / "noir.ico", sizes=[(64, 64), (48, 48), (32, 32)])
            Image.new("RGBA", (32, 32)).save(folder / "blank.ico")
            user32 = ctypes.WinDLL("user32")
            user32.LoadImageW.restype = wintypes.HANDLE
            user32.LoadImageW.argtypes = (wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT)
            user32.SendMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
            for which, name in ((1, "noir.ico"), (0, "blank.ico")):
                user32.SendMessageW(hwnd, 0x80, which, user32.LoadImageW(None, str(folder / name), 1, 0, 0, 0x10))
        except Exception:  # an icon is not worth failing to open over
            pass

    return handler


def _take_drops(window, bridge: Bridge) -> None:
    """Let files and folders be dropped on the window. The window library gives a dropped
    file its place only to a listener on this side, so the drop is listened for here."""
    try:
        from webview.dom import DOMEventHandler

        ignore = DOMEventHandler(lambda event: None, True, True)
        window.dom.document.events.dragenter += ignore
        window.dom.document.events.dragover += ignore
        window.dom.document.events.drop += DOMEventHandler(bridge._dropped, True, True)
    except Exception:  # an older window library: choosing files still works
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="concierge.ui.workspace", description="Noir's workspace window")
    parser.add_argument("--practice", action="store_true", help="keep nothing: what is made is gone when the window closes")
    parser.add_argument("--check", action="store_true", help="open nothing; say whether the page has every file it asks for")
    parser.add_argument("--debug", action="store_true", help="open the page's developer tools")
    args = parser.parse_args(argv)
    gone = missing()
    if gone or args.check:
        print(f"Missing: {', '.join(gone)}" if gone else "The workspace has every file it asks for.")
        return 1 if gone else 0
    import webview

    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(WORKSPACE_APP_ID)
    bridge = Bridge(SavedWorkspace(None if args.practice else saved_path()))
    if not args.practice:
        from ...execution import Runtime

        bridge._runtime = Runtime(bridge._tell)
    x, y, width, height = open_size(_work_area())
    window = webview.create_window(WORKSPACE_TITLE, str(PAGES / PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                                   min_size=SMALLEST, background_color=PAGE_COLOUR, text_select=True)
    bridge._window = window
    window.events.before_show += _dress(window, PAGE_COLOUR)
    window.events.loaded += lambda: _take_drops(window, bridge)
    webview.start(debug=args.debug)  # nothing listens for the close: X closes it and the program ends
    return 0
