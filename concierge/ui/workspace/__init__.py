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
import hashlib
import json
import os
import re
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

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
PAGE_COLOUR = "#0e0e10"  # the ground of the look in noir.css (--bg), so the window is never another colour while its page loads
END_SECONDS = 3.0  # what is still under way when the window goes may take this long, and no longer
SHOW_SECONDS = 0.4  # for the running copy to show a window that was closed to the clock, before it is brought forward
OPEN_SHARE = 0.9  # of the screen when it opens, as the app's window does
SMALLEST = (640, 560)  # half of a small screen, for working side by side
SIGN_IN_SIZE = (540, 780)  # a place's own sign-in page, in a window of its own
OWN_PAGE = "{name}'s own page · {address}"  # that window's title: whose page it is, and the address it is on
ON_THE_WAY = "Signing in to {name} · now on {address}"
NOT_YET_ANYWHERE = "Signing in to {name}"  # a page with no address of its own (blank, or made in the window): nothing is said after "now on"  # on any other site's page (a school's own sign-in): never called the place's own
MAX_SHOWN_ADDRESS = 90
MAX_SHOWN_HOST = 60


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


DRAFT_ENDS = ("Finished", "Incomplete", "Failed")  # a run's ends that are worth a word; one the user stopped is not
NO_RUNTIME = "This is a practice run: no model is used, so tasks can't be started."


class Bridge:
    """What the page can ask of this side. It is little on purpose: keep the workspace,
    let the user point at a folder or a file of their own, hand a task to the engine, and
    set up Noir's connections: to the places the user's work lives, and to the plans an
    agent may run on."""

    def __init__(self, saved: SavedWorkspace, runtime=None, connections=None, plans=None):
        self._saved = saved
        self._runtime = runtime  # concierge.execution.Runtime, or None in a practice run
        self._connections = connections  # concierge.connections.Connections; a practice one unless given
        self._plans = plans  # concierge.plans.Plans; a practice one unless given
        self._own_words = None  # concierge.writing.Writing: how the user writes; a practice one unless given
        self._rules = None  # concierge.ai_rules.AIRules: what each course lets them use AI for; a practice one unless given
        self._hand = None  # concierge.hand_in.HandIns: what was opened to hand in, and what came of it; a practice one unless given
        self._background = None  # background.Background, or None in a practice run: closing the window then ends it
        self._window = None

    def _tell(self, event: dict) -> None:
        """What the engine says happened, passed to the page as it is."""
        if self._window is None:
            return
        self._window.evaluate_js(f"window.noir.store.heard({json.dumps(event)})")
        if self._background is not None and event.get("type") in DRAFT_ENDS:
            # A draft the user started has ended, maybe with the window closed to the clock: the page knows which runs are drafts, and of what.
            draft = self._window.evaluate_js(f"window.noir.app.drafted({json.dumps(event.get('run'))})")
            if isinstance(draft, dict):
                self._background.ended(str(draft.get("title") or ""), event["type"], str(draft.get("id") or ""))

    def _places(self):
        """Noir's connections. Unless real ones were handed over, a practice run's: made-up
        places, with nothing fetched, nothing kept and the password store never touched."""
        if self._connections is None:
            from ...connections import Connections

            self._connections = Connections(practice=True)
        return self._connections

    def _told_places(self, listing: dict) -> None:
        """What the connections hold now, after they were read again with nobody asking."""
        self._handing().heard()  # work handed in since: noted before the page draws
        if self._window is not None:
            self._ai().look_again()
            self._window.evaluate_js(f"window.noir.connections.heard({json.dumps(listing)})")
        self._news(listing)

    def _news(self, listing: dict) -> dict:
        """The places were read again: what is new is said by the clock, where the window isn't looked at."""
        if self._background is not None:
            self._background.heard(listing)
        return listing

    # ---- closing the window to the clock (background.py)

    def background(self) -> dict:
        """For Settings: whether closing the window leaves Noir by the clock, and whether it starts with Windows."""
        if self._background is None:
            return {"here": False, "why": "", "keep": False, "starts": False}
        return self._background.told()

    def set_background(self, keep: bool | None = None, starts: bool | None = None) -> dict:
        if self._background is None:
            return {"ok": False, **self.background()}
        return self._background.choose(keep=keep, starts=starts)

    def close_answer(self, keep: bool) -> dict:
        """What the user said when the window was closed for the first time: stay by the clock, or end."""
        return self._background.answer(bool(keep)) if self._background is not None else {"ok": False, **self.background()}

    def connections(self) -> dict:
        """Every connection there is, as declared and as it stands, and everything due that was read."""
        return self._places().listing()

    def connect(self, key: str, way: str, values: dict) -> dict:
        """Connect a place with what the user typed. A secret goes from here to the
        computer's password store and is never handed back. A way in that ends at the
        place's own sign-in opens that page in the user's browser and is then waited for:
        the page is told when the browser has come back (noir.connections.heard). A way whose
        sign-in is the place's own page in a window opens that window (sign_in_window), once the
        user has agreed to what the way says of itself; the page is never handed its address."""
        return self._opened(self._places().connect(key, way, values if isinstance(values, dict) else {}))

    def _opened(self, done: dict) -> dict:
        """A place's own sign-in goes to the user's browser. Its address is not the page's to have."""
        address = done.pop("open", "") if isinstance(done, dict) else ""
        if address:
            done["opened"] = self.open_link(address)
        return done

    def sign_in_place(self, key: str) -> dict:
        """Open a place's sign-in again: the one being waited for, or a new one with what
        is kept, for a place that no longer takes the old one."""
        return self._opened(self._places().sign_in(key))

    def stop_connecting(self, key: str) -> dict:
        """Give up on a sign-in that is being waited for. What was connected before stays."""
        return self._places().stop_connecting(key)

    def material(self, key: str) -> dict:
        """What a connected place lists to give a task: asked for when the user opens the list, never before."""
        return self._places().material(key)

    def fetch_material(self, key: str, what: str) -> dict:
        """One thing from a connected place, for a task: kept as a file in the app's own
        folder and handed back by its place there, or as words in a practice run."""
        return self._places().fetch(key, what)

    def disconnect(self, key: str) -> dict:
        return self._places().disconnect(key)

    def check_connections(self, asked: bool = False, key: str = "") -> dict:
        """Read every connected place again, now; or one. `asked`, with that one's key: the user pressed
        for that place, so if it is otherwise left alone (it wants a sign-in, or turned Noir away) it is
        tried once. Reading every place again is nobody asking about that one."""
        return self._news(self._places().check(str(key or ""), asked=bool(asked)))

    def match_course(self, key: str, ident: str, course: str = "", of: str = "") -> dict:
        """Say which of the user's courses one of a place's own courses is. Kept in Noir only."""
        return self._places().goes(key, ident, course, of)

    def mark_done(self, ident: str, done: bool) -> dict:
        """Tick a thing that is due Done in Noir, or take the tick off. Nothing at the place changes."""
        return self._places().mark(ident, bool(done))

    def ignore_thing(self, ident: str, on: bool) -> dict:
        """Put an assignment away (off Home, and no longer to do), or take it back. Nothing at the place changes."""
        return self._places().ignore(ident, bool(on))

    def hide_course(self, course: str, past: str = "", on: bool = True) -> dict:
        """Hide a course that is listed (an advising page, say), or show it again. Nothing at the place changes."""
        return self._places().hide_course(course, past, bool(on))

    def place_groups(self, key: str, course: str = "") -> dict:
        """The groups a connected place keeps its things in (a lecture site's folders), the ones named for a course first: asked for when the user opens the list."""
        return self._places().groups(key, str(course or ""))

    def find_lectures(self, key: str, on: bool = True) -> dict:
        """The user's one yes to having every course's own group at a place found and kept up with, or the end of it."""
        return self._places().find(key, bool(on))

    def course_lectures(self, course: str) -> dict:
        """What the places list for one course that is kept up with: read from this computer, no place is asked."""
        return self._places().lectures(str(course or ""))

    def lecture_material(self, key: str, course: str, ident: str) -> dict:
        """One of those for a task to work from: its file's place, or its words in a practice run."""
        return self._places().lecture(str(key or ""), str(course or ""), str(ident or ""))

    def follow_course(self, key: str, course: str, groups: list) -> dict:
        """Keep up with a course at a place, on the user's yes: what its chosen groups hold is fetched into a folder of Noir's own, now and as it comes."""
        return self._places().follow(key, course, groups)

    def unfollow_course(self, key: str, course: str) -> dict:
        """Stop keeping up with a course at a place. What was fetched stays."""
        return self._places().unfollow(key, course)

    def gather_course(self, key: str = "", course: str = "") -> dict:
        """Look now for what is new for the courses kept up with (or one)."""
        return self._places().gather(key, course)

    @staticmethod
    def _added(told: dict) -> list:
        """What the user added for a thing, with its words: a note's own, or a file's of a kind Noir reads."""
        from ...agents.files import SUPPORTED, read_pages

        added = []
        for one in told.get("added") if isinstance(told.get("added"), list) else []:
            if not isinstance(one, dict):
                continue
            text = one.get("text") if isinstance(one.get("text"), str) else ""
            if not text and isinstance(one.get("path"), str) and one["path"]:
                try:
                    place = Path(one["path"])
                    if place.is_file() and place.suffix.lower() in SUPPORTED:
                        text = "\n\n".join(words for _, words in read_pages(place) if words)
                except Exception:
                    text = ""  # a file that is gone or can't be read adds nothing
            pdf = isinstance(one.get("path"), str) and one["path"].lower().endswith(".pdf")  # shown as it looks, a scan with no words too
            if text.strip() or pdf:
                added.append({"name": str(one.get("name") or ""), "text": text, **({"path": one["path"]} if pdf else {})})
        return added

    def thing_asks(self, told: dict) -> dict:
        """What one thing asks, as its place shows it and question by question; or, where no place read it, what the user
        added for it, read the same way. `told`: {"ids": every id its row stands for, "added": each {"name", "text"} or
        {"name", "path"}}. A path is read only when it is a file of a kind Noir reads. Nothing is asked of any place."""
        told = told if isinstance(told, dict) else {}
        return self._places().asks(told.get("ids") if isinstance(told.get("ids"), list) else [], self._added(told))

    def thing_pictures(self, told: dict) -> dict:
        """Questions of a PDF, or all its pages, as pictures: `which` holds names `thing_asks` gave ("0/q2") and the rest of `told` is
        what that was asked with. Only of a PDF that belongs to that thing."""
        told = told if isinstance(told, dict) else {}
        added = [{"name": str(one.get("name") or ""), "path": one["path"]} for one in told.get("added") or [] if isinstance(one, dict) and isinstance(one.get("path"), str) and one["path"].lower().endswith(".pdf")] \
            if isinstance(told.get("added"), list) else []
        return self._places().pictures(told.get("ids") if isinstance(told.get("ids"), list) else [], told.get("which") if isinstance(told.get("which"), list) else [], added)

    def thing_material(self, idents: list) -> dict:
        """What one thing asks, for a question or a draft to work from: its words as a file, and its PDFs as the files they are."""
        return self._places().brought(idents if isinstance(idents, list) else [])

    def agree_place(self, key: str) -> dict:
        """The user's yes to what a connected place's way in can now also do."""
        return self._places().agree(str(key or ""))

    def split_thing(self, idents: list, whole: bool) -> dict:
        """Show one thing as a single question, or by its page's own numbering again. Kept in Noir only."""
        return self._places().split_as(idents, bool(whole))

    def course_whole(self, sources, name: str, past: str = "") -> dict:
        """What was read of one course: its syllabus, how the grade is made up, its work and its materials by name. `sources`:
        the places that list it; the first that read it whole answers. `past`: the term that is over it is looked at in, else ""."""
        told = {"ok": False, "why": ""}
        for source in (sources if isinstance(sources, list) else [sources])[:6]:
            told = self._places().course(str(source or ""), str(name or ""), str(past or ""))
            if told.get("ok"):
                break
        return told

    def course_pictures(self, source: str, name: str, which: list, past: str = "") -> dict:
        """Pages of a course's syllabus as pictures, where it is a PDF: `which` holds names `course_whole` gave ("0/p2")."""
        return self._places().course_pictures(str(source or ""), str(name or ""), which if isinstance(which, list) else [], str(past or ""))

    def set_shares(self, source: str, course: str, parts=None, term: str = "") -> dict:
        """The user's own word on how one course's grade is made up: its parts with their shares. With none, the course's own decide again. Kept in Noir only."""
        return self._places().set_shares(str(source or ""), str(course or ""), parts if isinstance(parts, list) else None, str(term or ""))

    def place_score(self, source: str, course: str, ident: str, part: str = "") -> dict:
        """Say which part of a course's grade one score is in, or leave it to its name again. Kept in Noir only."""
        return self._places().place_score(str(source or ""), str(course or ""), str(ident or ""), str(part or ""))

    def read_place_now(self, key: str) -> dict:
        """Ask the helper in the user's browser to read a place again now."""
        return self._places().read_now(str(key or ""))

    def fetch_file_again(self, ident: str, course: str, file: str) -> dict:
        """Ask the helper once more for a file an assignment links to."""
        return self._places().fetch_again(str(ident or ""), str(course or ""), str(file or ""))

    def show_helper(self) -> bool:
        """Open the folder the browser helper is loaded from, in the system's own file window. Only that folder."""
        from ...browser import extension_dir

        if self._places().practice or sys.platform != "win32":
            return False
        import os

        try:
            os.startfile(str(extension_dir()))  # noqa: S606 - the app's own folder, by its own name
            return True
        except OSError:
            return False

    def sort_thing(self, ident: str, sort: str = "") -> dict:
        """Say what sort of thing one is (work to hand in, an exam, something else), or leave it to its name again. Kept in Noir only."""
        return self._places().sort_as(ident, sort)

    def part_thing(self, idents, part: str = "") -> dict:
        """Say which part of its course's grade a thing is, or several of one course; "-" for none of them, and nothing to leave it to the
        syllabus again. Kept in Noir only."""
        return self._places().part_as(idents if isinstance(idents, list) else [idents], str(part or ""))

    def choose_series(self, source: str, course: str, title: str, choice: str) -> dict:
        """Hide calendar events that repeat under one name from Home, keep them, or show them again."""
        return self._places().series(source, course, title, choice)

    def paste_list(self, key: str, course: str, text: str, of: str = "", keep: bool = False) -> dict:
        """Read a course's list pasted from a place Noir can't reach: what was found, and kept only when asked."""
        return self._places().paste(key, course, text, of, bool(keep))

    def remove_list(self, key: str, course: str) -> dict:
        """Take one course's pasted list away."""
        return self._places().unpaste(key, course)

    def _models(self):
        """The plans an agent may run on. Unless real ones were handed over, a practice
        run's: a made-up plan, with no app looked for or started and nothing kept."""
        if self._plans is None:
            from ...plans import Plans

            self._plans = Plans(practice=True)
        return self._plans

    def models(self, fresh: bool = False) -> dict:
        """What an agent can run on besides this computer: each plan as it stands (its app
        installed, signed in, switched on here, the models it offers). `fresh`: ask the apps
        again now. No sign-in is in it: the companies' own apps hold those."""
        return self._models().listing(bool(fresh))

    def use_plan(self, plan: str, on: bool) -> dict:
        """Switch a plan on or off for Noir's agents. Nobody is signed out of anything."""
        return self._models().use(str(plan), bool(on))

    def sign_in_plan(self, plan: str) -> dict:
        """Open the company's own app at its sign-in, in a window of its own. Noir sees none of it."""
        return self._models().sign_in(str(plan))

    def get_plan(self, plan: str) -> dict:
        """Open the way to install the company's app."""
        return self._models().get(str(plan))

    def skills(self) -> dict:
        """The skills a task can be started from, each as words: the app's own and the
        user's. A practice run has only the app's own, and reads nothing of the user's."""
        from ... import skills

        return skills.listing(shipped_only=not self._saved.kept)

    def save_skill(self, told: dict) -> dict:
        """One of the user's own skills made or changed from the form, on their press: a SKILL.md in their skills
        folder and nowhere else. Noir's own are never changed. A practice run keeps nothing."""
        from ... import skills

        if not self._saved.kept:
            return {"ok": False, "why": skills.PRACTICE}
        return skills.save(told)

    def delete_skill(self, ident: str) -> dict:
        """One of the user's own skills deleted, after the page has asked. Tasks given with it keep it as it was."""
        from ... import skills

        if not self._saved.kept:
            return {"ok": False, "why": skills.PRACTICE}
        return skills.remove(ident)

    def add_skill(self, place: str) -> dict:
        """A skill written for another app, from the SKILL.md (or its folder) the user chose: its words copied, nothing run."""
        from ... import skills

        if not self._saved.kept:
            return {"ok": False, "why": skills.PRACTICE}
        return skills.add(place)

    def keep_where(self, told: dict) -> dict:
        """The file a result would be kept as, for the page to say before the user presses. Nothing is written."""
        from ... import keeping

        told = told if isinstance(told, dict) else {}
        if not self._saved.kept:
            return {"ok": False, "why": keeping.PRACTICE}
        return keeping.where(told.get("folder"), told.get("name"))

    def keep_result(self, told: dict) -> dict:
        """Keep a result as a file in the folder the user chose, with what it was made from
        beside it. Only ever on the user's own press: no run of an agent writes a file."""
        from ... import keeping

        told = told if isinstance(told, dict) else {}
        if not self._saved.kept:
            return {"ok": False, "why": keeping.PRACTICE}
        return keeping.keep(told.get("folder"), told.get("name"), told.get("text"), told.get("beside") if isinstance(told.get("beside"), list) else [])

    def runtime(self) -> dict:
        """Whether a task can be started, and why not, in words for the user."""
        return self._runtime.state() if self._runtime else {"connected": False, "why": NO_RUNTIME, "model": ""}

    def start(self, brief: dict) -> dict:
        if not self._runtime:
            return {"ok": False, "why": NO_RUNTIME}
        # What the user said of a course's rule on AI holds here, whatever page or button a task was started from.
        brief, why = self._ai().hold(brief if isinstance(brief, dict) else {})
        return {"ok": False, "why": why} if why else self._runtime.start(self._voiced(brief))

    # ---- what each course lets them use AI for (concierge/ai_rules.py)

    def _ai(self):
        """What Noir read of each course's rule on AI, and what the user said of it. Unless a real one was handed over, a practice
        run's: made-up syllabuses, no model asked, nothing kept."""
        if self._rules is None:
            from ...ai_rules import AIRules, practice_reader

            self._rules = AIRules(None, self._places().ai_rules, practice_reader, self._ai_read, practice=True, whose=self._places().whose)
        return self._rules

    def _ai_read(self) -> None:
        """A rule was read by the model on this computer: the page looks again."""
        if self._window is not None:
            self._window.evaluate_js("window.noir.rules.heard()")

    def ai_rules(self, what: str = "", told=None) -> dict:
        """Each course's rule on AI as its syllabus words it, what Noir takes it to mean, and what the user said it allows. `what` is
        "say" (`told`: course, answer, and for one assignment thing and mark), "agreed", or "seen"; anything else only looks."""
        told, rules = told if isinstance(told, dict) else {}, self._ai()
        if what == "say":
            return rules.say(told.get("course"), told.get("answer"), told.get("thing"), told.get("mark"))
        if what == "agreed":
            return rules.agreed(told.get("course"), told.get("thing"))
        return rules.seen() if what == "seen" else rules.listing()

    def course_sites(self, what: str = "", told=None) -> dict:
        """The websites courses keep outside their course site: "agree" to reading some (`keys`, of the ones `shown`), "add" one by its address, "stop",
        "read" one now, "follow" one to where it moved, the word on its "dates" (`ids`, or none of them), offering them "again", and which "date" a row goes by."""
        told, places = told if isinstance(told, dict) else {}, self._places()
        key = str(told.get("key") or "")
        does = {"agree": lambda: places.sites_agree(told.get("keys"), told.get("shown")), "add": lambda: places.sites_add(told.get("course"), told.get("link")), "stop": lambda: places.sites_stop(key), "read": lambda: places.sites_read(key),
                "follow": lambda: places.sites_follow(key), "dates": lambda: places.sites_dates(key, told.get("ids")), "again": lambda: places.sites_ask_again(key), "date": lambda: places.site_date(told.get("id"), told.get("use") is True)}
        return does[what]() if what in does else {"ok": True, "listing": places.listing()}

    # ---- handing in (concierge/hand_in.py)

    def _handing(self):
        """What Noir opened to hand in, and what came of it. Unless a real one was handed over, a practice run's: no page is opened and no file made."""
        if self._hand is None:
            from ...hand_in import HandIns

            self._hand = HandIns(None, self._places(), practice=True)
        return self._hand

    def hand_in(self, what: str = "", told=None) -> dict:
        """Handing one thing in, up to the press that is the user's own: `what` is "look" (how it stands where it is handed in, and what would go), "pdf",
        "open" (the page, in the user's own browser), "filled" (how the helper's filling went), "back" (they came back to this window), "drop" (no
        more of this one), or "fill" (the helper on or off); anything else only looks at what was opened. Nothing is handed in from here."""
        told, own = told if isinstance(told, dict) else {}, self._handing()
        if what == "open":
            # A draft of a course they said allows none is no draft to hand over, whatever page the press came from.
            _, why = self._ai().hold({"draft": {}, "course": str(told.get("course") or ""), "thing": str((told.get("ids") or [""])[0])}) if told.get("way") != "own" else ({}, "")
            return {"ok": False, "why": why} if why else own.open(told)
        does = {"look": lambda: own.look(told), "pdf": lambda: own.pdf(told), "filled": lambda: own.filled(told.get("order")), "back": own.back, "drop": lambda: own.drop(told.get("ids")),
                "fill": lambda: own.switch(told.get("on") is True, told.get("agreed") is True)}
        return does[what]() if what in does else own.listing()

    # ---- how the user writes (concierge/writing.py)

    def _writing(self):
        """What Noir knows of how the user writes. Unless a real one was handed over, a practice run's, which keeps nothing."""
        if self._own_words is None:
            from ...writing import Writing

            self._own_words = Writing(None, self._models(), self._places().typed, practice=True)
        return self._own_words

    def _voiced(self, brief: dict) -> dict:
        """A draft's brief with what goes along of how the user writes. It is put in here and never by the page, so nothing goes that
        they haven't ticked."""
        draft = brief.get("draft") if isinstance(brief, dict) else None
        if not isinstance(draft, dict):
            return brief
        draft = {key: value for key, value in draft.items() if key != "voice"}
        try:
            voice = self._writing().voice(str(draft.get("thing") or ""), str(draft.get("course") or ""), str(draft.get("title") or ""))
        except Exception:  # noqa: BLE001 - a draft is worth more than its voice
            voice = None
        return {**brief, "draft": {**draft, **({"voice": voice} if voice else {})}}

    def writing(self, what: str = "", told: dict | None = None) -> dict:
        """What Noir knows of how the user writes, and what they do about it: `what` is one of these words and nothing else. Every answer
        but the offers, the files and the two drafts is the whole of it again, for the page to draw."""
        own, told = self._writing(), told if isinstance(told, dict) else {}
        does = {
            "": own.listing,
            "learn": lambda: own.learn(told.get("changes"), told.get("notes")),
            "offers": lambda: {"offers": own.offers()},
            "file": self._own_files,
            "take": lambda: own.take(told.get("picked")),
            "drop": lambda: own.drop(str(told.get("id") or "")),
            "refuse": lambda: own.refuse(told.get("keys")),
            "use": lambda: own.use(told.get("on") is True),
            "use pieces": own.use_pieces,
            "compare": lambda: own.compare(str(told.get("model") or "")),
            "stop": own.stop,
            "choose": lambda: own.choose(str(told.get("pair") or ""), str(told.get("pick") or "")),
            "forget": own.forget,
        }
        return does[what]() if what in does else own.listing()

    def _own_files(self) -> dict:
        """Files the user chose as work they wrote themselves: the words of each, read here and handed to the page, kept only once they say so."""
        from ... import writing
        from ...agents import files

        out, why = [], ""
        for place in [Path(one) for one in self.pick_files()][:writing.MOST_PIECES]:
            try:
                text = "\n\n".join(words for _, words in files.read_pages(place)).strip() if place.suffix.lower() in files.SUPPORTED else ""
            except Exception:  # noqa: BLE001 - a file that can't be read is said so, by its name
                text = ""
            if text:
                out.append({"name": place.stem, "text": text[:writing.MAX_TEXT], "words": writing.count(text), "from": writing.FILE})
            else:
                why = writing.NO_WORDS.format(name=place.name)
        return {"files": out, "why": why}

    def answer(self, run: str, yes: bool) -> None:
        if self._runtime:
            self._runtime.answer(run, yes)

    def stop(self, run: str) -> None:
        if self._runtime:
            self._runtime.stop(run)

    def load(self) -> dict:
        text = self._saved.read()  # first: only then is it known whether anything can be kept
        return {"text": text, "kept": self._saved.kept, "after": self._saved.after, **({"why": self._saved.why} if self._saved.why else {})}

    def samples(self) -> str:
        """Where the sample documents that come with the app are on this computer."""
        return str(SAMPLES)

    def save(self, text: str, number: int = 0) -> bool:
        return self._saved.write(text, number)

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
        from ...execution import NO, fit
        from ...plans import Plans

        told = []
        for brief in briefs or []:
            if not isinstance(brief, dict):
                continue
            verdict = fit(brief)
            key = (brief.get("agent") or {}).get("model")
            if verdict["fit"] != NO and Plans.is_plan(key):
                # An agent set to run on a plan: whether that plan can be used now, said while the task is written, and
                # who would write. The engine asks the same again at the start, and runs nothing on another model instead.
                state = self._models().state(key)
                if state["ok"]:
                    verdict = {**verdict, "writes": {"name": state["name"], "plan": state["plan"], "company": state["company"]}}
                else:
                    verdict = {**verdict, "fit": NO, "why": state["why"], "line": state["why"], "needs": ""}
            told.append(verdict)
        return told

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


def shown_address(url: str) -> str:
    """An address as the sign-in window's title shows it: the site first, then the page, and nothing that was asked of it.
    A site's name is its end, so a long one is cut at its start: cut at its end, a long name that began like the place's
    own hid the site it was."""
    try:
        parts = urlsplit(str(url or ""))
    except ValueError:
        return ""
    if not parts.netloc:
        return ""
    site = parts.netloc if len(parts.netloc) <= MAX_SHOWN_HOST else f"…{parts.netloc[1 - MAX_SHOWN_HOST:]}"
    text = f"{parts.scheme}://{site}{parts.path}"
    return text if len(text) <= MAX_SHOWN_ADDRESS else f"{text[:MAX_SHOWN_ADDRESS - 1]}…"


def _title(name: str, own: str, url: str) -> str:
    """The sign-in window's title for the page it is on: the place's own page only when it is at the place's own address."""
    try:
        there = urlsplit(str(url or "")).netloc.lower() == urlsplit(own).netloc.lower() and urlsplit(str(url or "")).scheme == urlsplit(own).scheme
    except ValueError:
        there = False
    address = shown_address(url)
    return (OWN_PAGE if there else ON_THE_WAY if address else NOT_YET_ANYWHERE).format(name=name, address=address)


class _SignInWindow:
    """What Noir's connections hold of a sign-in window: a way to close it and to bring it forward."""

    def __init__(self, window):
        self._window = window

    def close(self) -> None:
        def shut():
            for act in (self._window.clear_cookies, self._window.destroy):  # nothing of the sign-in stays in the window's own keeping
                try:
                    act()
                except Exception:
                    pass  # a window the user closed first

        # Not on the caller's thread: the window library waits for a page that never loaded before it closes one.
        threading.Thread(target=shut, name="noir-sign-in-window", daemon=True).start()

    def show(self) -> None:
        try:
            self._window.restore()
            self._window.show()
        except Exception:
            pass


def sign_in_window(name: str, address: str, on_page, on_closed):
    """A place's own sign-in page, in a window of its own, for a place with no sign-in made for
    other programs. The page is the place's: nothing of Noir's is put into it, it is handed none
    of the app's side, and its title, which no page can change, says the address it is on, and
    that it is the place's own page only while it is at the place's own address. Each page it
    reaches is told to Noir's connections, with a way to ask for the cookies the window holds
    for it; what is typed on the page is never looked at.

    The window library adds a small script of its own to every page of every window it shows,
    this one's too: it lets a page ask for the window to be moved and shows a page's alerts as
    the system's. With no js_api it reaches nothing of Noir's."""
    import webview

    x, y, width, height = _work_area()
    wide, tall = min(SIGN_IN_SIZE[0], width), min(SIGN_IN_SIZE[1], height)
    window = webview.create_window(_title(name, address, address), address, width=wide, height=tall,
                                   x=x + (width - wide) // 2, y=y + (height - tall) // 2, min_size=(min(420, wide), min(520, tall)), text_select=True)

    def cookies() -> list:
        return [{"name": key, "value": morsel.value, "domain": morsel["domain"]} for cookie in window.get_cookies() or [] for key, morsel in cookie.items()]

    def loaded() -> None:
        url = window.get_current_url() or ""
        try:
            window.set_title(_title(name, address, url))
        except Exception:
            pass
        on_page(url, cookies)

    window.events.loaded += loaded
    window.events.closed += on_closed
    return _SignInWindow(window)


_held: list = []  # the guards this window holds, as long as it is open


def _named(folder: Path) -> str:
    """What this data folder's workspace is called among Windows' own named things."""
    return "NoirAgents.Workspace." + hashlib.sha1(str(Path(folder).resolve()).lower().encode("utf-8")).hexdigest()[:16]


def first_workspace(folder: Path) -> bool:
    """False when a workspace window is already open on this data folder. Each window holds its own copy of what is kept and
    writes it whole, so with two open, the ticks and hidden lectures chosen in one went when the other next read Canvas.
    Another folder (a practice run's, a test's) is its own."""
    if sys.platform != "win32":
        return True
    import ctypes

    name = f"Local\\{_named(folder)}"
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel32.CreateMutexW(None, False, name)
    if handle and ctypes.get_last_error() == 183:  # it was there already
        kernel32.CloseHandle(ctypes.c_void_p(handle))
        return False
    _held.append(handle)
    return True


def _bring_forward(title: str = WORKSPACE_TITLE) -> bool:
    """The workspace window already open, brought to the front as it was. Only a window of its own kind counts, so a folder
    that happens to be called so is left alone."""
    if sys.platform != "win32":
        return False
    import ctypes

    user32 = ctypes.windll.user32
    user32.FindWindowExW.restype = ctypes.c_void_p
    user32.FindWindowExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p]
    hwnd = None
    while hwnd := user32.FindWindowExW(None, hwnd, None, title):
        kind = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(ctypes.c_void_p(hwnd), kind, 256)
        if kind.value.startswith("WindowsForms10."):
            # Restored only if it was minimized, and asked of the window itself, as the app's own window does it: ShowWindow's
            # restore took a maximized window down to its normal size (the third review), and called from outside the window's
            # thread it brought the app's window back with its page black.
            if user32.IsIconic(ctypes.c_void_p(hwnd)):
                user32.PostMessageW(ctypes.c_void_p(hwnd), 0x0112, 0xF120, 0)  # WM_SYSCOMMAND, SC_RESTORE
            user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
            return True
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="concierge.ui.workspace", description="Noir's workspace window")
    parser.add_argument("--practice", action="store_true", help="keep nothing: what is made is gone when the window closes")
    parser.add_argument("--check", action="store_true", help="open nothing; say whether the page has every file it asks for")
    parser.add_argument("--debug", action="store_true", help="open the page's developer tools")
    parser.add_argument("--quiet", action="store_true", help="start by the clock, with no window until it is asked for (what Windows runs when it starts Noir)")
    args = parser.parse_args(argv)
    gone = missing()
    if gone or args.check:
        print(f"Missing: {', '.join(gone)}" if gone else "The workspace has every file it asks for.")
        return 1 if gone else 0
    folder = saved_path().parent
    from .background import Background, Desk, Doorbell

    if not args.practice and not first_workspace(folder):
        if not args.quiet:
            # The window may be closed to the clock, where only the copy that is running can show it: asked, then brought forward.
            if sys.platform == "win32" and Doorbell(_named(folder)).ring():
                time.sleep(SHOW_SECONDS)
            _bring_forward()
        return 0
    import webview

    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(WORKSPACE_APP_ID)
    bridge = Bridge(SavedWorkspace(None if args.practice else saved_path()))
    if not args.practice:
        from ...ai_rules import FILE_NAME as RULES
        from ...ai_rules import AIRules, reader
        from ...connections import Connections
        from ...execution import Runtime
        from ...hand_in import FILE_NAME as HANDED
        from ...hand_in import HandIns
        from ...plans import Plans, end_started
        from ...writing import FILE_NAME as WRITING
        from ...writing import Writing

        bridge._plans = Plans()
        bridge._runtime = Runtime(bridge._tell, plans=bridge._plans)
        bridge._connections = Connections(opener=sign_in_window)
        bridge._own_words = Writing(folder / WRITING, bridge._plans, bridge._connections.typed)
        bridge._rules = AIRules(folder / RULES, bridge._connections.ai_rules, reader(), bridge._ai_read, whose=bridge._connections.whose)
        bridge._background = Background(folder, Desk(WORKSPACE_APP_ID), WORKSPACE_APP_ID, page=lambda script: bridge._window.evaluate_js(script), worth=bridge._connections.connected)
        bridge._hand = HandIns(folder / HANDED, bridge._connections, say=bridge._background.said)
        bridge._hand.start()
        if args.quiet and not bridge._background.keep:
            return 0  # started with Windows, but told since not to stay by the clock
        bridge._connections.watch(bridge._told_places)  # read again every few hours, while the window is open or closed to the clock
    x, y, width, height = open_size(_work_area())
    window = webview.create_window(WORKSPACE_TITLE, str(PAGES / PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                                   min_size=SMALLEST, background_color=PAGE_COLOUR, text_select=True, hidden=bool(args.quiet and bridge._background))
    bridge._window = window
    window.events.before_show += _dress(window, PAGE_COLOUR)
    window.events.loaded += lambda: _take_drops(window, bridge)
    if not args.practice:
        # A place's sign-in window goes with Noir's own: left open, the program went on with only that page, and Noir
        # couldn't be opened again until it was closed.
        window.events.closed += bridge._connections.stop
        window.events.before_show += lambda: bridge._background.take(window)  # its closes are asked about from here on
        window.events.closed += bridge._background.stop
        if sys.platform == "win32":
            Doorbell(_named(folder)).listen(bridge._background.open)  # Noir started a second time: this window, wherever it is
    webview.start(debug=args.debug)  # the program ends when the window is gone: closed, or quit from the icon by the clock
    if not args.practice:
        for run in list(bridge._runtime.runs.values()):
            run.stopped.set()  # an answer nobody can see any more is not waited for
            run.answered.set()
        end_started()  # and a plan's app is ended here: the program is gone before the run could end it, and the app went on, on the user's plan
    return 0


def run(argv: list[str] | None = None) -> int:
    """The program: the window, and its end. A call of the page's that was still under way (the places being read as it was closed)
    held the program open with nothing to see, and Noir couldn't be started again until it was over. What is written is written whole
    and then put in place, so nothing is left half done."""
    ended = main(argv)
    until = time.monotonic() + END_SECONDS
    for one in threading.enumerate():
        if one is not threading.current_thread() and not one.daemon:
            one.join(max(0.0, until - time.monotonic()))
    if any(one is not threading.current_thread() and not one.daemon and one.is_alive() for one in threading.enumerate()):
        for told in (sys.stdout, sys.stderr):  # none, where Windows started it with no console: asked to flush nothing, it never ended
            try:
                told.flush()
            except (AttributeError, OSError, ValueError):
                pass
        os._exit(ended)
    return ended
