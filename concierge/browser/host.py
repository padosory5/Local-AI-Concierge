"""The small program the browser starts so the helper can hand Noir what it read.

A browser lets an extension talk to one program on the computer, named for it beforehand, by plain
messages on that program's own input and output (native messaging). This is that program. The browser
starts it when Noir's helper asks, and only for that helper: the browser checks the helper's identity
before it starts anything, and this checks it once more. No door is opened on the computer that a web
page, or another program, could knock on.

It does three things and nothing else:
- writes what the helper read (a school's lists, a file an assignment links to) into Noir's own folder,
  whole and then put in place, so a reader never sees half a file;
- tells the helper what Noir asks for (`orders.json`: read now, fetch these files of these courses), as
  numbers and names only, never an address;
- says the helper is there (`status.json`), so Noir's window can say so.

What the helper sends is data and is kept as data: sizes are capped, names are made safe, and nothing
of it is ever run. Noir reads it later with its own checks (connections/canvas_whole.py).

Only the standard library is used: this starts each time the browser does, and must start at once.
Run as `python -m concierge.browser.host <folder> <the helper's origin>`; the browser adds the origin.
"""

from __future__ import annotations

import base64
import json
import os
import re
import struct
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

EXTENSION_ID = "maccbjcnjhjglijfiicjhfdobldaiodk"  # from the key in the helper's manifest: the same wherever it is loaded from
ORIGIN = f"chrome-extension://{EXTENSION_ID}/"
KINDS = ("canvas",)  # the kinds of site the helper reads
MAX_MESSAGE = 64 * 1024 * 1024  # what a browser will send in one message
MAX_REPLY = 900_000  # a browser takes at most 1 MB back
MAX_COURSE_BYTES = 8 * 1024 * 1024
MAX_COURSES = 120  # with the courses of terms that are over, which come as a name, a term and a grade
MAX_FILE_BYTES = 30 * 1024 * 1024
MAX_ORDERED = 20
PUT_TRIES, PUT_WAIT = 10, 0.2  # how often a file another program has open is tried again, and how long is waited between
LOOK_SECONDS = 1.0  # how often Noir's orders are looked at
SEEN_SECONDS = 20.0  # how often "the helper is there" is written again
A_SITE = re.compile(r"^https://[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?(?::\d{1,5})?$")
A_NUMBER = re.compile(r"^\d{1,24}$")
AN_ORDER = re.compile(r"^[0-9a-f]{32}$")
ORDER_SECONDS = 120  # an order to look at a course, or to put an answer in a page, is good for this long
MAX_FILL = 120_000  # characters of an answer put in a page
HOWS = ("opened", "filled", "written", "other", "person", "timed", "signed_out", "no_box", "failed")  # how a filling went, in the helper's words
MAX_FILLED = 20
NOT_IN_A_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def site_dir(site: str) -> str:
    """The folder one site's reading is kept in, from its address."""
    return re.sub(r"[^a-z0-9.-]", "_", site.split("://", 1)[-1].lower())[:120] or "site"


def safe_name(name) -> str:
    plain = " ".join(NOT_IN_A_NAME.sub(" ", str(name or "")).split()).strip(". ")[:120].strip(". ")
    return plain or "file"


def write_whole(path: Path, text: str | bytes) -> None:
    """Written beside its place and then put there, so a reader never sees half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_name(path.name + ".writing")
    if isinstance(text, bytes):
        draft.write_bytes(text)
    else:
        draft.write_text(text, encoding="utf-8")
    for turn in range(PUT_TRIES):
        try:
            os.replace(draft, path)
            return
        except PermissionError:  # another program is reading it just now (Noir itself, a virus scanner): it lets go in a moment
            if turn + 1 == PUT_TRIES:
                raise
            time.sleep(PUT_WAIT)


def lately(stamp, clock: str) -> bool:
    """Whether an order was given in the last two minutes: one left over from before is never carried out."""
    try:
        given, at = (datetime.fromisoformat(str(one).replace("Z", "+00:00")) for one in (stamp, clock))
    except ValueError:
        return False
    return -5 <= (at - given).total_seconds() <= ORDER_SECONDS


def read_json(path: Path, otherwise):
    try:
        told = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return otherwise
    return told if isinstance(told, type(otherwise)) else otherwise


def _with_what_it_had(course: dict, before: dict | None) -> dict:
    """A course as it was just read, with what was read of it before in place of each list that couldn't be read this time."""
    trouble = course.get("trouble") if isinstance(course.get("trouble"), dict) else {}
    if not before or before.get("skipped") or course.get("skipped"):
        return course
    kept = {name: before[name] for name in ("groups", "modules", "tabs", "pages") if name in trouble and before.get(name)}
    return {**course, **kept, **({"stale": True} if "groups" in kept else {})}


class Host:
    def __init__(self, folder: Path, send, clock=now):
        self.folder = folder
        self.send = send  # one message to the helper
        self.clock = clock
        self.pending: dict[str, dict] = {}  # by site: the courses of a reading under way
        self.status: dict = {"version": "", "sites": [], "paused": False}
        self.lock = threading.Lock()
        self.told = None  # the orders last told to the helper

    # -- what Noir asks for

    def orders(self) -> dict:
        """Noir's orders as the helper is told them: whether to read now, and which files to fetch. Numbers and a site's
        own address only: Noir can't name an address for the helper to fetch."""
        asked = read_json(self.folder / "orders.json", {})
        files = []
        for one in asked.get("files") if isinstance(asked.get("files"), list) else []:
            if isinstance(one, dict) and A_SITE.match(str(one.get("site", ""))) and A_NUMBER.match(str(one.get("course", ""))) and A_NUMBER.match(str(one.get("file", ""))):
                got = read_json(self.folder / "sites" / site_dir(one["site"]) / "files.json", {})
                if f"{one['course']}/{one['file']}" not in got:
                    files.append({"site": one["site"], "course": str(one["course"]), "file": str(one["file"])})
        read = asked.get("read")
        looks = [{"id": one["id"], "site": one["site"], "course": str(one["course"])} for one in (asked.get("looks") if isinstance(asked.get("looks"), list) else [])
                 if isinstance(one, dict) and AN_ORDER.match(str(one.get("id", ""))) and A_SITE.match(str(one.get("site", ""))) and A_NUMBER.match(str(one.get("course", ""))) and lately(one.get("at"), self.clock())]
        fill = self._fill(asked.get("fill"))
        return {"type": "orders", "read": read if isinstance(read, int) and not isinstance(read, bool) else 0, "files": files[:MAX_ORDERED],
                **({"typed": True} if asked.get("typed") is True else {}),  # whether to hand on what the user typed there, which they agreed to apart
                **({"reads": False} if asked.get("reads") is False else {}),  # the site is read another way: the helper is there to put answers in, and reads nothing
                **({"looks": looks[-MAX_ORDERED:]} if looks else {}), **({"fill": fill} if fill else {})}

    def _fill(self, one) -> dict | None:
        """One answer to put in one hand-in page, on the user's press in Noir: by the site's own numbers, for the person Noir reads as. Told
        once: from when the helper says it opened the page, it is no longer an order."""
        if not isinstance(one, dict) or not AN_ORDER.match(str(one.get("id", ""))) or not A_SITE.match(str(one.get("site", ""))) or not lately(one.get("at"), self.clock()):
            return None
        if not all(A_NUMBER.match(str(one.get(name, ""))) for name in ("course", "assignment", "user")) or not isinstance(one.get("html"), str) or not 0 < len(one["html"]) <= MAX_FILL:
            return None
        if one["id"] in read_json(self.folder / "filled.json", {}):
            return None
        return {**{name: str(one[name]) for name in ("id", "site", "course", "assignment", "user", "html")}, "title": str(one.get("title", ""))[:300], "says": str(one.get("says", ""))[:40]}

    def tell_orders(self, always: bool = False) -> None:
        orders = self.orders()
        if always or orders != self.told:
            self.told = orders
            self.send(orders)

    # -- what the helper says

    def _say_status(self) -> None:
        with self.lock:
            write_whole(self.folder / "status.json", json.dumps({**self.status, "seen": self.clock()}))

    def hear(self, message) -> None:
        """One message from the helper. Anything that is not what it should be is passed over: nothing is answered to it."""
        if not isinstance(message, dict):
            return
        kind = message.get("type")
        if kind in ("hello", "status"):
            sites = []
            for one in message.get("sites") if isinstance(message.get("sites"), list) else []:
                if isinstance(one, dict) and A_SITE.match(str(one.get("site", ""))):
                    sites.append({"site": one["site"], "kind": one.get("kind") if one.get("kind") in KINDS else "",
                                  "state": str(one.get("state", ""))[:40], "at": str(one.get("at", ""))[:40], "why": str(one.get("why", ""))[:300]})
            with self.lock:
                self.status = {"version": str(message.get("version", ""))[:20], "sites": sites[:20], "paused": message.get("paused") is True}
            self._say_status()
            if kind == "hello":
                self.tell_orders(always=True)
        elif kind == "course":
            site, course = str(message.get("site", "")), message.get("course")
            if not A_SITE.match(site) or not isinstance(course, dict) or not A_NUMBER.match(str(course.get("id", ""))):
                return
            if len(json.dumps(course)) > MAX_COURSE_BYTES:
                return
            held = self.pending.setdefault(site, {})
            if len(held) < MAX_COURSES:
                held[str(course["id"])] = {**course, "id": str(course["id"]), "read": self.clock()}
        elif kind == "read":
            self._finish(message)
        elif kind == "file":
            self._file(message)
        elif kind == "look":
            self._look(message)
        elif kind == "filled" and AN_ORDER.match(str(message.get("id", ""))) and message.get("how") in HOWS:
            told = {**read_json(self.folder / "filled.json", {}), message["id"]: {"how": message["how"], "at": self.clock()}}
            write_whole(self.folder / "filled.json", json.dumps(dict(list(told.items())[-MAX_FILLED:])))

    def _look(self, message: dict) -> None:
        """One course's work looked at again, between two readings: what it lists now takes the place of what was kept of it, and
        nothing else of the reading changes."""
        site, course, groups = str(message.get("site", "")), str(message.get("course", "")), message.get("groups")
        if not A_SITE.match(site) or not A_NUMBER.match(course) or not isinstance(groups, list) or len(json.dumps(groups)) > MAX_COURSE_BYTES:
            return
        where = self.folder / "sites" / site_dir(site) / "read.json"
        kept = read_json(where, {})
        mine = next((one for one in kept.get("courses", []) if isinstance(one, dict) and str(one.get("id")) == course), None)
        if mine is None:
            return
        mine.update(groups=[one for one in groups if isinstance(one, dict)], read=self.clock())
        if A_NUMBER.match(str(message.get("me", ""))):
            kept["me"] = str(message["me"])
        write_whole(where, json.dumps(kept))

    def _finish(self, message: dict) -> None:
        """A reading is whole: kept in place of the one before. A course Canvas still lists that couldn't be read this
        time keeps what was read of it before, with when that was; so does each of its lists. Until 26 December 2026 a
        course whose list of assignments failed once was kept with no work at all, and lost what the user had said of it."""
        site, kind = str(message.get("site", "")), message.get("kind")
        if not A_SITE.match(site) or kind not in KINDS:
            return
        read = self.pending.pop(site, {})
        where = self.folder / "sites" / site_dir(site) / "read.json"
        before = {str(course.get("id")): course for course in read_json(where, {}).get("courses", []) if isinstance(course, dict)}
        listed = [str(one) for one in message.get("listed") if A_NUMBER.match(str(one))][:MAX_COURSES] if isinstance(message.get("listed"), list) else list(read)
        if message.get("partly") is True:  # the site didn't say which courses are over: one that was there and isn't named now may be one of them
            listed += [one for one in before if one not in listed][:max(0, MAX_COURSES - len(listed))]
        courses = [_with_what_it_had(read[one], before.get(one)) if one in read else {**before[one], "stale": True} for one in listed if one in read or one in before]
        report = [one for one in message.get("report") if isinstance(one, dict)][:300] if isinstance(message.get("report"), list) else []
        write_whole(where, json.dumps({"version": 1, "site": site, "kind": kind, "read": self.clock(), "helper": self.status.get("version", ""), "courses": courses, "report": report,
                                       **({"me": str(message["me"])} if A_NUMBER.match(str(message.get("me", ""))) else {})}))  # who the site said was asking, by its number: an answer is only ever put in that person's page
        self.send({"type": "kept", "site": site, "courses": len(courses)})

    def _file(self, message: dict) -> None:
        site, course, ident = str(message.get("site", "")), str(message.get("course", "")), str(message.get("file", ""))
        if not A_SITE.match(site) or not A_NUMBER.match(course) or not A_NUMBER.match(ident):
            return
        base = self.folder / "sites" / site_dir(site)
        index = read_json(base / "files.json", {})
        if isinstance(message.get("failed"), str):
            index[f"{course}/{ident}"] = {"failed": message["failed"][:300], "when": self.clock()}
        else:
            try:
                raw = base64.b64decode(str(message.get("data", "")), validate=True)
            except ValueError:
                return
            if not raw or len(raw) > MAX_FILE_BYTES:
                index[f"{course}/{ident}"] = {"failed": "It is too big for Noir to keep." if raw else "It came with nothing in it.", "when": self.clock()}
            else:
                name = safe_name(message.get("name"))
                kept = Path("files") / course / f"{ident}-{name}"
                try:
                    write_whole(base / kept, raw)
                    index[f"{course}/{ident}"] = {"name": name, "path": kept.as_posix(), "size": len(raw), "type": str(message.get("mime", ""))[:100], "got": self.clock()}
                except OSError:  # said, or it would be fetched again every few seconds, and shown at the site as opened each time
                    index[f"{course}/{ident}"] = {"failed": "Noir couldn't keep it on this computer. Your disk may be full.", "when": self.clock()}
        write_whole(base / "files.json", json.dumps(index))
        self.send({"type": "kept", "site": site, "file": ident})

    # -- while the helper holds the line

    def watch(self, stop: threading.Event) -> None:
        last = 0.0
        while not stop.wait(LOOK_SECONDS):
            try:
                self.tell_orders()
                if time.monotonic() - last >= SEEN_SECONDS:
                    last = time.monotonic()
                    self._say_status()
            except Exception:
                pass  # a full disk, a file held open: tried again at the next look


def read_message(stream):
    """One message as a browser frames it: four bytes of length, then that much JSON. None at the end."""
    head = stream.read(4)
    if len(head) < 4:
        return None
    (size,) = struct.unpack("<I", head)
    if size > MAX_MESSAGE:
        return None
    body = stream.read(size)
    if len(body) < size:
        return None
    try:
        return json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return {}


def write_message(stream, lock, message) -> None:
    body = json.dumps(message).encode("utf-8")
    if len(body) > MAX_REPLY:
        return
    with lock:
        stream.write(struct.pack("<I", len(body)) + body)
        stream.flush()


def main(argv=None, stdin=None, stdout=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    # The browser says which extension is asking, as the first thing after what this was started with. Only Noir's helper is answered.
    if len(argv) < 2 or argv[1] != ORIGIN:
        return 2
    folder = Path(argv[0])
    if stdin is None or stdout is None:
        if sys.platform == "win32":
            import msvcrt

            msvcrt.setmode(sys.stdin.fileno(), os.O_BINARY)
            msvcrt.setmode(sys.stdout.fileno(), os.O_BINARY)
        stdin, stdout = sys.stdin.buffer, sys.stdout.buffer
    lock = threading.Lock()
    host = Host(folder, lambda message: write_message(stdout, lock, message))
    stop = threading.Event()
    threading.Thread(target=host.watch, args=(stop,), name="noir-helper-orders", daemon=True).start()
    try:
        while True:
            message = read_message(stdin)
            if message is None:
                break  # the browser closed the line: the helper is gone, or the browser is
            try:
                host.hear(message)
            except Exception:
                pass  # one message that couldn't be kept mustn't end the line
    finally:
        stop.set()
    return 0


if __name__ == "__main__":
    sys.exit(main())
