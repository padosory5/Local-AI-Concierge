"""A result kept as a file on the user's computer (the school pilot, step 3).

The user wanted what Noir makes of a lecture kept on the computer. This is the one place a
workspace result is written outside Noir's own folder, so it is narrow on purpose:

- only when the user presses the button that says where it will go; no run writes a file
- one Markdown file, under a name nothing has yet: nothing is ever written over
- only into a folder that is there and is not the system's own
- what the result was made from can be put beside it, so the two can be read together: a
  file is copied, never moved, and pasted text is written as a text file

Every refusal is a sentence for the user. Nothing here knows what a result is about.
"""

from __future__ import annotations

import os
import re
import shutil
import sys
from pathlib import Path

MAX_NAME = 80                  # of a file's name, without its ending
MAX_TEXT_BYTES = 2_000_000     # of one result
MAX_BESIDE = 6                 # things a result was made from, put beside it
MAX_BESIDE_MB = 25             # of one file copied beside a result
NOT_IN_A_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
WINDOWS_OWN_NAMES = {"CON", "PRN", "AUX", "NUL", *[f"COM{n}" for n in range(1, 10)], *[f"LPT{n}" for n in range(1, 10)]}
SYSTEM_FOLDERS = ([Path(os.environ[name]) for name in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData") if os.environ.get(name)]
                  if sys.platform == "win32" else [Path(place) for place in ("/System", "/Library", "/Applications", "/usr", "/bin", "/sbin", "/etc", "/private", "/var", "/opt")])
NO_FOLDER = "No folder is chosen yet. Choose where it should be kept."
NOT_THERE = "{folder} isn't there any more. Choose another folder."
NOT_ALLOWED = "{folder} belongs to the system, so nothing is written there. Choose a folder of your own."
NOTHING_TO_KEEP = "There is nothing to keep: the result has no words."
TOO_BIG = "The result is too long to keep as one file."
NOT_WRITTEN = "It couldn't be written in {folder}. Check that the folder can be written to, or choose another."
PRACTICE = "This is a practice run, which keeps nothing: no file is written."
NOT_COPIED = "it couldn't be copied"
TOO_BIG_TO_COPY = f"it is larger than {MAX_BESIDE_MB} MB"
GONE = "it isn't there any more"


def file_name(name: object) -> str:
    """A name a file can have on any system, from what a task or a file is called."""
    plain = " ".join(NOT_IN_A_NAME.sub(" ", str(name or "")).split()).strip(". ")[:MAX_NAME].strip(". ")
    return plain if plain and plain.split(".")[0].upper() not in WINDOWS_OWN_NAMES else "Result"


def _free(target: Path) -> Path:
    """target, or "name (2).ext" where that name is taken."""
    candidate, number = target, 2
    while candidate.exists():
        candidate = target.with_name(f"{target.stem} ({number}){target.suffix}")
        number += 1
    return candidate


def _folder(folder: object) -> tuple[Path | None, str]:
    text = str(folder or "").strip()
    if not text:
        return None, NO_FOLDER
    path = Path(text)
    try:
        if not path.is_dir():
            return None, NOT_THERE.format(folder=text)
        resolved = path.resolve()
        if resolved == Path(resolved.anchor) or any(resolved.is_relative_to(own.resolve()) for own in SYSTEM_FOLDERS):
            return None, NOT_ALLOWED.format(folder=text)
    except OSError:
        return None, NOT_THERE.format(folder=text)
    return path, ""


def where(folder: object, name: object) -> dict:
    """The file a result would be kept as, for the user to read before they press: the
    whole place, under a name that is free now. Nothing is written."""
    path, why = _folder(folder)
    if path is None:
        return {"ok": False, "why": why}
    return {"ok": True, "path": str(_free(path / f"{file_name(name)}.md")), "folder": str(path)}


def _written(target: Path, text: str) -> Path | None:
    """The text as a new file, never over one that is there: by another name if one took it meanwhile."""
    for _ in range(3):
        target = _free(target)
        try:
            with target.open("x", encoding="utf-8", newline="\n") as file:
                file.write(text.rstrip("\n") + "\n")
            return target
        except FileExistsError:
            continue
        except OSError:
            return None
    return None


def keep(folder: object, name: object, text: object, beside: list | tuple = ()) -> dict:
    """Write a result as a Markdown file in a folder of the user's, and put what it was made
    from beside it. Says where everything went, and what could not be put beside it and why."""
    path, why = _folder(folder)
    if path is None:
        return {"ok": False, "why": why}
    words = str(text or "")
    if not words.strip():
        return {"ok": False, "why": NOTHING_TO_KEEP}
    if len(words.encode("utf-8")) > MAX_TEXT_BYTES:
        return {"ok": False, "why": TOO_BIG}
    kept = _written(path / f"{file_name(name)}.md", words)
    if kept is None:
        return {"ok": False, "why": NOT_WRITTEN.format(folder=str(path))}
    also, left = [], []
    for one in [one for one in beside or [] if isinstance(one, dict)][:MAX_BESIDE]:
        called, kind, place = str(one.get("name") or "what it was made from"), one.get("kind"), str(one.get("where") or "")
        if kind == "note" and place.strip():
            if len(place.encode("utf-8")) > MAX_TEXT_BYTES:
                left.append({"name": called, "why": TOO_BIG_TO_COPY})
                continue
            made = _written(path / f"{kept.stem} - {file_name(called)}.txt", place)
            (also if made else left).append(str(made) if made else {"name": called, "why": NOT_COPIED})
        elif kind == "file" and place.strip():
            source = Path(place)
            try:
                if not source.is_file():
                    left.append({"name": called, "why": GONE})
                elif source.parent.resolve() == path.resolve():
                    also.append(str(source))  # already in that folder: it stays as it is
                elif source.stat().st_size > MAX_BESIDE_MB * 1024 * 1024:
                    left.append({"name": called, "why": TOO_BIG_TO_COPY})
                else:
                    also.append(str(shutil.copy2(source, _free(path / file_name(source.name)))))
            except OSError:
                left.append({"name": called, "why": NOT_COPIED})
    return {"ok": True, "path": str(kept), "folder": str(path), "also": also, "left": left}
