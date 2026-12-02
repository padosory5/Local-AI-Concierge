"""What the workspace keeps between runs: one file holding the user's Spaces, agents,
tasks, resources and how they laid each Space out.

The page owns what is in it (web/store.js); this side only keeps it safe: it is written
whole, to a second file first and then swapped in, so a crash mid-write leaves the last
good one, and a file that can no longer be read is set aside, never written over. In a
practice run nothing is kept at all.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

FILE_NAME = "workspace.json"
MAX_BYTES = 4_000_000  # far more than any workspace of blocks is; a page gone wrong can't fill the disk


def saved_path() -> Path:
    """In the app's own folder, beside the chats and the agents."""
    from ...noir import data_dir

    return data_dir() / FILE_NAME


class SavedWorkspace:
    def __init__(self, path: Path | None):
        self.path = path  # None: a practice run, kept in memory until the window closes
        self._held = ""

    @property
    def kept(self) -> bool:
        return self.path is not None

    def read(self) -> str:
        """The saved workspace as the page wrote it, or nothing when there is none yet."""
        if self.path is None:
            return self._held
        try:
            text = self.path.read_text(encoding="utf-8")
        except OSError:
            return ""
        if _is_workspace(text):
            return text
        try:  # not ours to throw away: it stays beside the new one, under another name
            self.path.replace(self.path.with_name(self.path.name + ".unreadable"))
        except OSError:
            pass
        return ""

    def write(self, text: str) -> bool:
        if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_BYTES or not _is_workspace(text):
            return False
        if self.path is None:
            self._held = text
            return True
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            draft = self.path.with_name(self.path.name + ".writing")
            draft.write_text(text, encoding="utf-8")
            os.replace(draft, self.path)
        except OSError:
            return False
        return True


def _is_workspace(text: str) -> bool:
    try:
        return isinstance(json.loads(text), dict)
    except ValueError:
        return False
