"""Skills: a way of doing one kind of task, kept as words (the school pilot, step 3).

The user asked that what Noir can be set up to do comes from "plugins or skill sets that are
added into the app", and that nothing is settled in code or in a conversation. A skill is the
second kind of such a thing, after a connection (concierge/connections): a folder with one
file, SKILL.md, in the shape other apps already use for skill folders (a `name`, a
`description`, and the words of the task as its body), so a folder written for them can be
read here and one written here can be read by them.

Only words are read from a skill's folder. Nothing in it is run, and a script beside its
SKILL.md is never opened. What Noir itself needs to know is in the file's `metadata`, as
plain strings:

    noir-title    the name people see (else the folder's name, without its hyphens)
    noir-reads    "all": what goes with the task is read whole, part by part when it is long
    noir-keeps    "file": the result is one to keep as a file, in a folder the user chooses
    noir-gather   a line for each list to gather from every part and put at the end,
                  "Heading: what belongs under it"
    noir-starts   "due": the skill "Start on it" opens the task form with, on a thing that is due;
                  "lecture": the one "Make notes" starts from, on one of a course's lectures

Those are mechanics the engine has, and none of them says what a skill is for: the one that
comes with the app turns a lecture into study notes, and nothing but its own words knows it.
The app's own are in `shipped/`; the user's are folders in `skills` in the data folder, and
one of theirs with the name of a shipped one is used in its place.

Since step 4 the user makes, changes and deletes their own in the app (`save`, `remove`), and
adds one written for another app (`add`): only its SKILL.md is copied, and anything else in its
folder is left where it is and said. The app's own are never changed: they can only be copied.
Nothing is written anywhere but the user's skills folder, and only on the user's own press.
"""

from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import yaml

from ..noir import data_dir

SHIPPED = Path(__file__).resolve().parent / "shipped"
FILE_NAME = "SKILL.md"
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MAX_ID, MAX_NAME, MAX_ABOUT, MAX_ASK = 64, 60, 400, 2000
MAX_FILE_BYTES = 40_000
MAX_SKILLS = 60
MAX_GATHERS, GATHER_HEAD, GATHER_WHAT = 3, 80, 400
READS_ALL, KEEPS_FILE, STARTS_DUE, STARTS_LECTURE = "all", "file", "due", "lecture"
STARTS = {STARTS_DUE: "Offered on Start on it", STARTS_LECTURE: "Used by Make notes, on a course's lectures"}  # where each is used, in words for the Skills page
FRONT = re.compile(r"\A\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*\r?\n?(.*)\Z", re.S)


@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    about: str
    ask: str                 # the task's words, as the user can still change them before starting
    reads: str = ""          # READS_ALL, or nothing
    keeps: str = ""          # KEEPS_FILE, or nothing
    gather: tuple[tuple[str, str], ...] = ()
    shipped: bool = False
    starts: str = ""         # one of STARTS, or nothing

    def told(self) -> dict:
        return {"id": self.id, "name": self.name, "about": self.about, "ask": self.ask, "reads": self.reads, "keeps": self.keeps,
                "gather": [{"heading": heading, "what": what} for heading, what in self.gather], "shipped": self.shipped, "starts": self.starts, "used": STARTS.get(self.starts, "")}


def skills_dir() -> Path:
    """Where the user's own skills are: a folder each, in the data folder."""
    return data_dir() / "skills"


def _line(value: object, most: int) -> str:
    return " ".join(str(value if value is not None else "").split())[:most]


def read(folder: Path, shipped: bool = False) -> Skill | None:
    """One skill from its folder, or None when it is not one that can be used: no SKILL.md,
    one too big, no name or no words. Only that file is opened."""
    file = folder / FILE_NAME
    try:
        if not file.is_file() or file.stat().st_size > MAX_FILE_BYTES:
            return None
        found = FRONT.match(file.read_text(encoding="utf-8", errors="replace"))
        front = yaml.safe_load(found.group(1)) if found else None
    except (OSError, yaml.YAMLError):
        return None
    if not isinstance(front, dict):
        return None
    name = _line(front.get("name"), MAX_ID)
    ask = found.group(2).strip()[:MAX_ASK]
    if not ID.fullmatch(name) or name != folder.name or not ask:
        return None  # a skill goes by its folder's name, as the shape says
    extra = front.get("metadata") if isinstance(front.get("metadata"), dict) else {}
    gather = []
    for row in str(extra.get("noir-gather") or "").splitlines():
        heading, colon, what = row.partition(":")
        heading, what = _line(heading, GATHER_HEAD), _line(what, GATHER_WHAT)
        if colon and heading and what and len(gather) < MAX_GATHERS:
            gather.append((heading, what))
    return Skill(id=name, name=_line(extra.get("noir-title"), MAX_NAME) or name.replace("-", " ").capitalize(), about=_line(front.get("description"), MAX_ABOUT), ask=ask,
                 reads=READS_ALL if _line(extra.get("noir-reads"), 20).lower() == READS_ALL else "",
                 keeps=KEEPS_FILE if _line(extra.get("noir-keeps"), 20).lower() == KEEPS_FILE else "", gather=tuple(gather), shipped=shipped,
                 starts=next((one for one in STARTS if _line(extra.get("noir-starts"), 20).lower() == one), ""))


def load(own: Path | None = None, shipped_only: bool = False) -> list[Skill]:
    """Every skill that can be used: the app's own, then the user's, by name. One of the
    user's with a shipped one's name takes its place. `shipped_only`: a practice run, which
    reads nothing of the user's."""
    found: dict[str, Skill] = {}
    for root, shipped in ((SHIPPED, True),) + (() if shipped_only else ((own if own is not None else skills_dir(), False),)):
        try:
            folders = sorted(path for path in root.iterdir() if path.is_dir() and not path.name.startswith("."))
        except OSError:
            continue
        for folder in folders[:MAX_SKILLS]:
            skill = read(folder, shipped)
            if skill:
                found[skill.id] = skill
    return sorted(found.values(), key=lambda skill: (not skill.shipped, skill.name.lower()))


def listing(own: Path | None = None, shipped_only: bool = False) -> dict:
    """What a window is told: each skill as words, and where the user's own are kept."""
    return {"skills": [skill.told() for skill in load(own, shipped_only)], "where": "" if shipped_only else str(own if own is not None else skills_dir())}


# ---------------------------------------------------------------- the user's own, made and changed in the app

PRACTICE = "This is a practice run, which keeps nothing: no skill is saved."
NO_NAME = "Give the skill a name."
NO_ASK = "Say what the skill asks: the words a task starts from."
TOO_LONG = "{what} is too long: at most {most} characters."
NOT_YOURS = "That is one of Noir's own skills, which can't be changed. Make a copy of it to change."
NOT_FOUND = "That skill isn't here any more."
NOT_WRITTEN = "The skill couldn't be saved in {where}."
NOT_A_SKILL = "That isn't a skill Noir can read. A skill is a SKILL.md file, with a name and a description at its top and the words of the task below, or a folder holding one."
TAKEN_SHIPPED = "Noir has its own skill called {id}. Rename the copy you are adding, or leave it out."
TAKEN = "You already have a skill called {id}. Delete it first, or rename the one you are adding."
LEFT_BEHIND = "Only its SKILL.md was added. {count} beside it in its folder {were} left where {they}: Noir reads a skill's words, and runs nothing."
TOO_MANY = "You have as many skills as Noir keeps ({most}). Delete one first."


def _id_from(name: str, taken: set[str]) -> str:
    """A folder name for a new skill, from its name: lower case, hyphens, and one nothing else has."""
    base = re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")[:MAX_ID - 4] or "skill"
    made, number = base, 1
    while made in taken:
        number += 1
        made = f"{base}-{number}"
    return made


def _text(skill: Skill) -> str:
    """A skill as its SKILL.md: the shape other apps read, with Noir's own settings in its metadata."""
    extra = {"noir-title": skill.name}
    if skill.reads:
        extra["noir-reads"] = skill.reads
    if skill.keeps:
        extra["noir-keeps"] = skill.keeps
    if skill.starts:
        extra["noir-starts"] = skill.starts
    if skill.gather:
        extra["noir-gather"] = "\n".join(f"{heading}: {what}" for heading, what in skill.gather)
    front = yaml.safe_dump({"name": skill.id, "description": skill.about, "metadata": extra}, allow_unicode=True, sort_keys=False, width=1_000_000)
    return f"---\n{front}---\n\n{skill.ask.strip()}\n"


def _write(folder: Path, text: str) -> None:
    """SKILL.md written whole and put in place, so a skill is never half there."""
    folder.mkdir(parents=True, exist_ok=True)
    draft = folder / (FILE_NAME + ".writing")
    draft.write_text(text, encoding="utf-8", newline="\n")
    os.replace(draft, folder / FILE_NAME)


def save(told: dict, own: Path | None = None) -> dict:
    """One of the user's skills, made or changed from the form. `told["id"]` names the one being
    changed; without it a new one is made, its folder named from its name. One of Noir's own is never
    written. Hands back the skill as the window is told it, or why it wasn't saved."""
    told = told if isinstance(told, dict) else {}
    own = own if own is not None else skills_dir()
    name, about, ask = _line(told.get("name"), 10_000), _line(told.get("about"), 10_000), str(told.get("ask") or "").strip()
    if not name:
        return {"ok": False, "why": NO_NAME}
    if not ask:
        return {"ok": False, "why": NO_ASK}
    for what, value, most in (("The name", name, MAX_NAME), ("What it's for", about, MAX_ABOUT), ("What it asks", ask, MAX_ASK)):
        if len(value) > most:
            return {"ok": False, "why": TOO_LONG.format(what=what, most=most)}
    gather = []
    for row in (told.get("gather") or [])[:MAX_GATHERS] if told.get("reads") else []:
        heading, what = _line((row or {}).get("heading"), GATHER_HEAD), _line((row or {}).get("what"), GATHER_WHAT)
        if heading and what:
            gather.append((heading, what))
    shipped = {skill.id for skill in load(shipped_only=True)}
    mine = {skill.id for skill in load(own) if not skill.shipped}
    ident = _line(told.get("id"), MAX_ID)
    if ident:
        if ident in shipped and ident not in mine:
            return {"ok": False, "why": NOT_YOURS}
        if ident not in mine or not ID.fullmatch(ident):
            return {"ok": False, "why": NOT_FOUND}
    else:
        if len(mine) >= MAX_SKILLS:
            return {"ok": False, "why": TOO_MANY.format(most=MAX_SKILLS)}
        taken = shipped | mine | {path.name for path in own.iterdir()} if own.is_dir() else shipped | mine
        ident = _id_from(name, taken)
    skill = Skill(id=ident, name=name, about=about, ask=ask, reads=READS_ALL if told.get("reads") else "", keeps=KEEPS_FILE if told.get("keeps") else "",
                  gather=tuple(gather), starts=next((one for one in STARTS if told.get("starts") == one), ""))
    try:
        _write(own / ident, _text(skill))
    except OSError:
        return {"ok": False, "why": NOT_WRITTEN.format(where=own)}
    back = read(own / ident)
    if back is None:  # what was written must read back as the same skill, or it is said and not taken for saved
        return {"ok": False, "why": NOT_WRITTEN.format(where=own)}
    return {"ok": True, "skill": back.told(), "listing": listing(own)}


def remove(ident: str, own: Path | None = None) -> dict:
    """One of the user's skills deleted, on their press after a question: its SKILL.md, and its folder once that is
    empty. Anything else someone put in the folder stays. One of Noir's own is never deleted."""
    own = own if own is not None else skills_dir()
    ident = _line(ident, MAX_ID)
    folder = own / ident
    if not ID.fullmatch(ident) or read(folder) is None:
        return {"ok": False, "why": NOT_YOURS if ident in {skill.id for skill in load(shipped_only=True)} else NOT_FOUND}
    try:
        (folder / FILE_NAME).unlink()
        if not any(folder.iterdir()):
            folder.rmdir()
    except OSError:
        return {"ok": False, "why": NOT_WRITTEN.format(where=own)}
    return {"ok": True, "listing": listing(own)}


def add(place: str, own: Path | None = None) -> dict:
    """A skill written for another app, added from its SKILL.md or the folder holding one. Only that file is read
    and copied, word for word; anything else in its folder is left where it is, and said. Nothing in it is run."""
    own = own if own is not None else skills_dir()
    path = Path(str(place or "").strip())
    folder = path if path.is_dir() else path.parent
    file = folder / FILE_NAME if path.is_dir() else path
    if not file.is_file() or file.name.lower() != FILE_NAME.lower():
        return {"ok": False, "why": NOT_A_SKILL}
    try:
        if file.stat().st_size > MAX_FILE_BYTES:
            return {"ok": False, "why": NOT_A_SKILL}
        text = file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {"ok": False, "why": NOT_A_SKILL}
    found = FRONT.match(text)
    try:
        front = yaml.safe_load(found.group(1)) if found else None
    except yaml.YAMLError:
        front = None
    ident = _line(front.get("name"), MAX_ID) if isinstance(front, dict) else ""
    if not ID.fullmatch(ident) or not found.group(2).strip():
        return {"ok": False, "why": NOT_A_SKILL}
    if ident in {skill.id for skill in load(shipped_only=True)}:
        return {"ok": False, "why": TAKEN_SHIPPED.format(id=ident)}
    if (own / ident).exists():
        return {"ok": False, "why": TAKEN.format(id=ident)}
    if len([skill for skill in load(own) if not skill.shipped]) >= MAX_SKILLS:
        return {"ok": False, "why": TOO_MANY.format(most=MAX_SKILLS)}
    try:
        _write(own / ident, text)
    except OSError:
        return {"ok": False, "why": NOT_WRITTEN.format(where=own)}
    skill = read(own / ident)
    if skill is None:
        shutil.rmtree(own / ident, ignore_errors=True)  # the folder made here a moment ago, holding only what was just written
        return {"ok": False, "why": NOT_A_SKILL}
    try:
        # What else is in the skill's own folder: a folder chosen, or the one a SKILL.md chosen goes by. A SKILL.md lying
        # loose in Downloads has no folder of its own, and the rest of Downloads is not what was left behind.
        others = [one for one in folder.iterdir() if one != file] if path.is_dir() or folder.name == ident else []
    except OSError:
        others = []
    many = len(others)
    said = LEFT_BEHIND.format(count=f"{many} {'thing' if many == 1 else 'things'}", were="was" if many == 1 else "were", they="it is" if many == 1 else "they are") if many else ""
    return {"ok": True, "skill": skill.told(), "said": said, "listing": listing(own)}
