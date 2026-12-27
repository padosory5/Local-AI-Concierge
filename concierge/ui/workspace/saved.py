"""What the workspace keeps between runs: one file holding the user's Spaces, agents,
tasks, resources and how they laid each Space out.

The page owns what is in it (web/store.js); this side only keeps it safe: it is written
whole, to a second file first and then swapped in, so a crash mid-write leaves the last
good one, and a file that can no longer be read is set aside, never written over. One another
program holds is no missing file: it is tried again, and while it stays shut nothing is written
over it. In a practice run nothing is kept at all.
"""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

FILE_NAME = "workspace.json"
MAX_BYTES = 16_000_000  # some three hundred drafts; a page gone wrong can't fill the disk, and a save refused is said on the page
PAGE_APART = 1000
READ_TRIES, READ_WAIT = 6, 0.25  # a virus scanner or a sync tool lets go within a second or so
COPIES = 9  # of what another version of Noir wrote
HELD_SHUT = "Another program has Noir's saved work open, so Noir couldn't read it. Nothing is saved until you close Noir and open it again."


def saved_path() -> Path:
    """In the app's own folder, beside the chats and the agents."""
    from ...noir import data_dir

    return data_dir() / FILE_NAME


class SavedWorkspace:
    def __init__(self, path: Path | None):
        self.path = path  # None: a practice run, kept in memory until the window closes
        self._held = ""
        self.why = ""  # why nothing is kept, where that is no practice run
        self._version = None  # which version of the file was read: one of another is copied before it is written over
        self._lock = threading.Lock()  # each save comes on a thread of its own, and they share one draft
        self._last = 0  # the number of the newest save written: an older one that comes after it is let go

    @property
    def kept(self) -> bool:
        return self.path is not None and not self.why

    @property
    def after(self) -> int:
        """The number a page opened now counts its saves on from: past every one an earlier page may still have under way."""
        return self._last + PAGE_APART

    def read(self) -> str:
        """The saved workspace as the page wrote it, or nothing when there is none yet."""
        if self.path is None:
            return self._held
        raw, self.why = b"", ""
        for tried in range(READ_TRIES):
            try:
                raw = self.path.read_bytes()
                break
            except FileNotFoundError:
                return ""  # none yet
            except OSError:
                if tried == READ_TRIES - 1:
                    self.why = HELD_SHUT
                    return ""
                time.sleep(READ_WAIT)
        try:
            text = raw.decode("utf-8-sig")  # an editor may have put its mark at the front
        except ValueError:
            text = ""
        if _is_workspace(text):
            self._version = json.loads(text).get("version")
            return text
        try:  # not ours to throw away: it stays beside the new one, under another name
            self.path.replace(self.path.with_name(self.path.name + ".unreadable"))
        except OSError:
            pass
        return ""

    def write(self, text: str, number: int = 0) -> bool:
        if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_BYTES or not _is_workspace(text):
            return False
        if self.path is None:
            self._held = text
            return True
        if self.why:
            return False
        with self._lock:
            if isinstance(number, int) and number and number < self._last:
                return True  # the page's own later one is there already
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                now = json.loads(text).get("version")
                if self._version is not None and now != self._version and self.path.exists():
                    # One another version of Noir wrote, which the page can't use: it is kept beside, and never just written over.
                    # Each time it was used since is a copy of its own: the second time it was written over with none.
                    theirs, name = self.path.read_bytes(), f"{self.path.name}.version-{self._version}"
                    places = [self.path.with_name(name), *(self.path.with_name(f"{name}-{n}") for n in range(2, COPIES + 1))]
                    if not any(one.exists() and one.read_bytes() == theirs for one in places):
                        next((one for one in places if not one.exists()), places[-1]).write_bytes(theirs)
                self._version = now
                draft = self.path.with_name(self.path.name + ".writing")
                draft.write_text(text, encoding="utf-8")
                for tried in range(READ_TRIES):
                    try:
                        os.replace(draft, self.path)
                        break
                    except OSError:
                        if tried == READ_TRIES - 1:
                            raise
                        time.sleep(READ_WAIT)
            except OSError:
                return False
            self._last = number if isinstance(number, int) and number else self._last
        return True


def _is_workspace(text: str) -> bool:
    try:
        return isinstance(json.loads(text), dict)
    except ValueError:
        return False
