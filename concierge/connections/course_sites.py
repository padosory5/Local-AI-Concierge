"""What `Connections` does about the websites courses keep outside their course site (websites.py reads them).

One yes, site by site. `sites_told` lists what the courses lead to and hasn't been answered for; `sites_agree` is the
answer, and nothing is asked of a site before it. Then each is read about once a day, on a thread of its own, since a site is
asked a page at a time and a window must not wait on it (`read_sites`).

What is read goes three ways. A site's pages stand beside the course's own at its course site, after them (`_with_sites`), so its
syllabus names the parts of the grade and its rule on AI is found. The sheet an assignment leads to shows its questions
(`_site_asks`). And the dates it gives are listed, but only once the user has looked at them: the first time they are offered with
the page's own words beside each (`sites_dates`), and from then on what is new there goes on the list by itself and says so, and a
date that moves is told. A thing the course site or a hand-in site lists too is one row, theirs, and theirs is the date that
stands; where the two days differ that is said, and the user can have the website's (`site_date`).

A website knows nothing of what was handed in, so nothing from one is ever called overdue.
"""

from __future__ import annotations

import re
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from . import alike, canvas, canvas_whole, dated, websites
from .shape import MAX_COURSE, MAX_TITLE, ConnectionProblem, item, moment

KEY = websites.KEY
MAX_REFUSED = 200
MAX_LATER = 60
NOT_FOUND = "That website isn't one your courses lead to any more."
NOT_AN_ADDRESS = "That isn't a web address Noir can read. It needs a public page that starts with https://."
NOT_A_COURSE = "Say which course this website is for."
TICK_ONE = "Tick at least one website, or press Not now."


def _words(value, most: int = MAX_TITLE) -> str:
    return value[:most] if isinstance(value, str) else ""


def sound(told) -> dict:
    """The sites read, as kept: anything else in a file changed by hand is passed over, and an address Noir would never ask is none."""
    kept = {}
    for key, one in told.items() if isinstance(told, dict) else ():
        if not isinstance(key, str) or not isinstance(one, dict) or not _words(one.get("course")) or not websites.address(f"https://{_words(one.get('host'))}/"):
            continue
        start = websites.address(one["start"]) if _words(one.get("start")) else ""
        root = _words(one.get("root"), 400)
        found = []
        for thing in one["found"] if isinstance(one.get("found"), list) else []:
            try:
                date.fromisoformat(thing["due"])
                if all(isinstance(thing[name], str) for name in ("id", "title", "time", "line", "link", "page", "how")) and (not thing["time"] or re.fullmatch(r"[0-2]\d:[0-5]\d", thing["time"])):
                    found.append({**{name: thing[name] for name in ("id", "title", "due", "time", "line", "link", "page", "how")}, **({"unsure": True} if thing.get("unsure") is True else {})})
            except (TypeError, KeyError, ValueError):
                continue
        kept[key] = {**{name: _words(one.get(name), 400) for name in ("course", "of", "term", "host", "agreed", "state", "to", "tried", "checked", "from")}, "root": root if root.startswith("/") else "/", "start": start,
                     "dates": one["dates"] if one.get("dates") in ("yes", "no") else "", "refused": [ident for ident in one["refused"] if isinstance(ident, str)][-MAX_REFUSED:] if isinstance(one.get("refused"), list) else [],
                     "failed": {url: when for url, when in one["failed"].items() if isinstance(url, str) and isinstance(when, str)} if isinstance(one.get("failed"), dict) else {}, "found": found[: dated.MAX_THINGS],
                     "stale": one.get("stale") is True}
    return dict(list(kept.items())[: websites.MOST_SITES])


class CourseSites:
    """The part of `Connections` that is about courses' own websites. It keeps nothing of its own but what a reading of them needs."""

    def _start_sites(self) -> None:
        from . import FETCHED

        self._sites_kept = websites.Kept(self._path.parent / FETCHED / KEY / "read" if self._path else None)
        self._sites_sleep = time.sleep
        self._one_site = threading.Lock()  # one reading of the sites at a time
        self._sites_busy: set = set()  # the sites being read now, for a page to say so
        self._sites_next: list[tuple] = []  # the readings asked for while one ran
        self._sites_turn = threading.Lock()  # the two names above
        self._sites_found: dict[str, tuple] = {}  # what each reading of a course site leads to, by the reading it was found in
        self._sites_read = 0  # goes up with each reading, so what is made from the pages is made again

    # ------------------------------------------------------------ which sites there are

    def _lead_to(self) -> dict:
        """The websites the courses read whole lead to: {"sites", "shut"}, each with `of`, the place whose course it is. Nothing is asked."""
        from . import CATALOG

        out: dict = {"sites": [], "shut": []}
        for key, place in CATALOG.items():
            try:
                way = place.way(self._state[key].get("way")) if key in self._state else None
                if not way or not way.whole:
                    continue
                mark = str((way.key, self._reader(way).changed(), self._state[key].get("since")))
                if self._sites_found.get(key, ("",))[0] != mark:  # gone through once for each reading: a listing is made at every tick
                    found = self._reading_of(key)
                    handed = found[2].handed[0] if found and found[2].handed else None
                    self._sites_found[key] = (mark, websites.found(handed, place.name) if isinstance(handed, dict) else {"sites": [], "shut": []})
            except Exception:  # noqa: BLE001 - a reading that can't be made sense of leads nowhere, and stops no listing
                continue
            for name in out:
                out[name] += [{**one, "of": key} for one in self._sites_found[key][1][name]]
        return out

    def _sites(self) -> dict:
        return (self._state.get(KEY) or {}).get("sites") or {}

    def sites_told(self, due: dict) -> dict:
        """What a page is told of courses' own websites: {"place", "name", "consent", "offered", "shut", "sites"}. A site as told has where it is,
        how it stands in words, and, where its dates haven't been answered for, what was read there that no other place lists (`things`), and what one
        lists on another day (`differs`). Never a page's own markup."""
        lead, mine = self._lead_to(), self._sites()
        later = set(self._marks["sites"])
        rows = self._by_course([one for one in [*due["items"], *due["undated"], *due["rest"]] if one["source"] != KEY])
        told = []
        for key, one in sorted(mine.items(), key=lambda pair: (pair[1]["course"], pair[1]["host"])):
            offered, differs = [], []
            today = self._now().astimezone().date().isoformat()
            for thing in one["found"]:
                if thing["due"] < today:
                    continue
                other = self._site_match(self._site_item(one, thing), rows)
                line = {name: thing[name] for name in ("id", "title", "due", "line", "page")}
                if other is None or not other.get("due"):  # nothing lists it, or its own place gives it no date and it would go by this one
                    if not one["dates"] and not self._beyond(one["of"], thing["due"]):
                        offered.append(line)
                elif other.get("due") and self._own_day(other) != thing["due"]:
                    differs.append({**line, "id": other["id"], "title": other["title"], "place": self._place_name(other["source"]), "own": self._own_day(other), "used": self._marks["dates"].get(other["id"]) == "site"})
            kept = self._sites_kept.get(key)
            told.append({"key": key, "course": one["course"], "of": one["of"], "host": one["host"], "url": one["start"] or f"https://{one['host']}{one['root']}", "state": one["state"], "busy": key in self._sites_busy,
                         "says": websites.SAYS[one["state"]].format(to=urlsplit(one["to"]).netloc) if one["state"] in websites.SAYS else "", "to": urlsplit(one["to"]).netloc, "checked": one["checked"],
                         "pages": websites.counted(kept), "dates": one["dates"], "listed": sum(1 for each in (self._state.get(KEY) or {}).get("items", []) if each.get("site") == key and not self._beyond(one["of"], self._own_day(each))), "stale": one["stale"],
                         "things": offered, "differs": differs})
        known = {(one["course"], one["host"]) for one in mine.values()}
        offer = [{name: one[name] for name in ("key", "course", "host", "how")} | {"url": one["start"] or f"https://{one['host']}{one['root']}", **({"later": True} if one["key"] in later else {})}
                 for one in lead["sites"] if (one["course"], one["host"]) not in known]
        return {"place": KEY, "name": websites.DECLARATION.name, "consent": {"title": websites.CONSENT.title, "told": [list(pair) for pair in websites.CONSENT.told], "go": websites.CONSENT.go},
                "offered": offer, "shut": [{name: one[name] for name in ("course", "host", "what")} for one in lead["shut"]], "sites": told}

    @staticmethod
    def _place_name(key: str) -> str:
        from . import CATALOG

        return CATALOG[key].name if key in CATALOG else ""

    # ------------------------------------------------------------ the user's answers

    def _sites_state(self) -> dict:
        """The connection its things are listed under, made at the first yes."""
        return self._state.setdefault(KEY, {"way": websites.PUBLIC, "values": {}, "since": moment(self._now()), "items": [], "sites": {}})

    def _take_site(self, one: dict) -> None:
        self._sites_state()["sites"][one["key"]] = {
            "course": one["course"], "of": one.get("of", ""), "term": one.get("term", ""), "host": one["host"], "root": one["root"], "start": one["start"], "agreed": moment(self._now()), "state": "", "to": "", "tried": "", "checked": "",
            "from": "", "dates": "", "refused": [], "failed": {}, "found": [], "stale": False}
        self._marks["sites"] = [key for key in self._marks["sites"] if key != one["key"]]

    def sites_agree(self, keys, shown=None) -> dict:
        """The user's yes to some of the websites their courses lead to, and only those are ever asked. `shown`: every one they were
        shown: the rest are not offered again by themselves."""
        keys = {str(key) for key in keys} if isinstance(keys, list) else set()
        shown = [str(key) for key in shown if isinstance(key, str)] if isinstance(shown, list) else []
        with self._lock:
            offered = {one["key"]: one for one in self._lead_to()["sites"]}
            if keys and not keys & set(offered):
                return {"ok": False, "why": NOT_FOUND, "listing": self.listing()}
            for key in keys & set(offered):
                self._take_site(offered[key])
            self._marks["sites"] = [*dict.fromkeys([*self._marks["sites"], *[key for key in shown if key not in keys]])][-MAX_LATER:]
            self._write_file()
        if keys:
            self._sites_soon()  # what was just agreed to was never read, so it is due; the others wait for their day
        return {"ok": True, "listing": self.listing()}

    def sites_add(self, course: str, link: str) -> dict:
        """A course's website the user names themselves, where the course site doesn't lead to it: typing it is their yes to it."""
        course, url = " ".join(str(course or "").split())[:MAX_COURSE], websites.address(link if "://" in str(link or "") else f"https://{str(link or '').strip()}")
        with self._lock:
            named = self._sites_course(course)
            if not named:
                return {"ok": False, "why": NOT_A_COURSE, "listing": self.listing()}
            if not url:
                return {"ok": False, "why": NOT_AN_ADDRESS, "listing": self.listing()}
            host, code = urlsplit(url).netloc, websites._code({"code": named["course"], "name": named["course"]})
            self._take_site({**named, "key": f"{''.join(named['course'].lower().split())}@{host}", "host": host, "root": websites._root(url, code), "start": url})
            self._write_file()
        self._sites_soon()
        return {"ok": True, "listing": self.listing()}

    def _sites_course(self, name: str) -> dict | None:
        """A course some place lists, as that place names it: {"course", "of", "term"}."""
        from . import CATALOG, course_key, standing_lines

        for key, one in self._state.items():
            if key == KEY or CATALOG[key].beside:
                continue
            for each in [*one.get("items", []), *one.get("loose", []), *standing_lines(one.get("standing")), *(one.get("named") or [])]:
                if each.get("course") and course_key(each["course"]) == course_key(name):
                    return {"course": each["course"], "of": key, "term": each.get("term", "") if isinstance(each.get("term"), str) else ""}
        return None

    def sites_stop(self, key: str) -> dict:
        """Stop reading one website: what was read of it goes, and what it listed leaves the list. It isn't offered again by itself."""
        with self._lock:
            one = self._sites().get(str(key))
            if one is None:
                return {"ok": False, "why": NOT_FOUND, "listing": self.listing()}
            self._state[KEY]["sites"].pop(str(key))
            for name in ("done", "ignored", "sorts", "placed"):  # what they said of what only it listed goes with it: that was their own press
                self._marks[name] = {ident: value for ident, value in self._marks[name].items() if ident not in {each["id"] for each in self._state[KEY].get("items", []) if each.get("site") == str(key)}}
            self._sites_kept.drop(str(key))
            self._sites_read += 1
            self._marks["sites"] = [*[each for each in self._marks["sites"] if each != str(key)], str(key)][-MAX_LATER:]
            self._list_sites()
            if not self._state[KEY]["sites"]:
                self._state.pop(KEY)
            self._write_file()
        self._sites_changed({one["of"]})
        return {"ok": True, "listing": self.listing()}

    def sites_read(self, key: str) -> dict:
        """Read one website now: the user asked."""
        with self._lock:
            if str(key) not in self._sites():
                return {"ok": False, "why": NOT_FOUND, "listing": self.listing()}
        self._sites_soon(True, str(key))
        return {"ok": True, "listing": self.listing()}

    def sites_follow(self, key: str) -> dict:
        """The user's yes to where a website now leads."""
        with self._lock:
            one = self._sites().get(str(key))
            url = websites.address(one["to"]) if one else ""  # only one that moved leads anywhere (websites.read_site)
            if not url:
                return {"ok": False, "why": NOT_FOUND, "listing": self.listing()}
            host = urlsplit(url).netloc
            self._state[KEY]["sites"].pop(str(key))
            self._sites_kept.drop(str(key))
            fresh = f"{''.join(one['course'].lower().split())}@{host}"
            self._take_site({**one, "key": fresh, "host": host, "root": websites._root(url, websites._code({"code": one["course"], "name": one["course"]})), "start": url})
            self._sites()[fresh].update({name: one[name] for name in ("dates", "refused", "from")})  # what they said of its dates still holds
            for each in self._state[KEY].get("items", []):
                if each.get("site") == str(key):
                    each["site"] = fresh
            self._write_file()
        self._sites_soon()
        return {"ok": True, "listing": self.listing()}

    def sites_dates(self, key: str, idents=None) -> dict:
        """The user's word on what a website's pages say is due, once they have looked: the ones to list (`idents`), the rest left out for
        good; or, with none, that its dates are not wanted at all. What it adds later goes on the list by itself."""
        with self._lock:
            one = self._sites().get(str(key))
            if one is None:
                return {"ok": False, "why": NOT_FOUND, "listing": self.listing()}
            today = self._now().astimezone().date().isoformat()
            wanted = {str(ident) for ident in idents} if isinstance(idents, list) else set()
            offered = {thing["id"] for site in self.sites_told(self._due())["sites"] if site["key"] == str(key) for thing in site["things"]}
            one["dates"] = "yes" if wanted or idents == [] else "no"
            if one["dates"] == "yes":
                one["refused"] = [*dict.fromkeys([*[ident for ident in one["refused"] if ident not in wanted], *sorted(offered - wanted)])][-MAX_REFUSED:]
                one["from"] = one["from"] or today  # what was due before they looked is nothing to do now, and isn't listed
            self._list_sites()
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def sites_ask_again(self, key: str) -> dict:
        """Offer a website's dates again, after the user said they didn't want them."""
        with self._lock:
            one = self._sites().get(str(key))
            if one is None:
                return {"ok": False, "why": NOT_FOUND, "listing": self.listing()}
            one.update({"dates": "", "refused": [], "from": ""})
            self._list_sites()
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    def site_date(self, ident: str, use: bool) -> dict:
        """Which of two dates one row goes by: its own place's, or its course's website's."""
        from . import NOT_LISTED

        with self._lock:
            if use:
                due = self._due()
                if not any(row["id"] == str(ident) and row.get("site_due") for row in [*due["items"], *due["undated"], *due["rest"]]):
                    return {"ok": False, "why": NOT_LISTED, "listing": self.listing()}
            self._marks["dates"].pop(str(ident), None)
            if use:
                self._marks["dates"][str(ident)] = "site"
                for old in list(self._marks["dates"])[:-MAX_REFUSED]:
                    self._marks["dates"].pop(old)
            self._write_file()
            return {"ok": True, "listing": self.listing()}

    # ------------------------------------------------------------ reading them

    def _sites_soon(self, asked: bool = False, only: str = "") -> None:
        """Read what is due to be read, on a thread of its own: a site is asked a page at a time. A practice run reads its made-up one at once."""
        if self.practice:
            self.read_sites(asked, only)
            return
        with self._sites_turn:
            if self._one_site.locked():
                self._sites_next += [(asked, only)] if (asked, only) not in self._sites_next else []
                return
        threading.Thread(target=self.read_sites, args=(asked, only), name="noir-sites", daemon=True).start()

    def _ago(self, when: str) -> float:
        try:
            return (self._now() - datetime.fromisoformat(when.replace("Z", "+00:00"))).total_seconds()
        except (ValueError, AttributeError):
            return float("inf")

    def read_sites(self, asked: bool = False, only: str = "") -> None:
        """Read each website the user said yes to that is due: about once a day, or now when they ask (`asked`). One that wants a sign-in, or keeps
        programs out, is asked again only by them. The sheet of an assignment put up since is fetched without waiting for the day."""
        with self._one_site:
            changed = set()
            for key, one in list(self._sites().items()):
                if (only and key != only) or self._stop.is_set():
                    continue
                try:
                    if self._read_one_site(key, dict(one), asked):
                        changed.add(one["of"])
                except Exception:  # noqa: BLE001 - one site that can't be made sense of mustn't stop the others
                    pass
                finally:
                    self._sites_busy.discard(key)
            if changed:
                self._sites_changed(changed)
        with self._sites_turn:
            after, self._sites_next = self._sites_next, []
        for asked, only in after:
            self.read_sites(asked, only)

    def _sites_changed(self, places: set) -> None:
        """What a course says of itself holds its website's word: the course site's own reading, on this computer already, is gone through again."""
        for key in places:
            if key in self._state and self._reading_of(key):
                with self._one_check:
                    self._read(key)
        self._say()

    def _read_one_site(self, key: str, one: dict, asked: bool) -> bool:
        found = self._reading_of(one["of"]) if one["of"] in self._state else None
        handed = found[2].handed[0] if found and found[2].handed and isinstance(found[2].handed[0], dict) else {}
        courses = [canvas_whole.course_name(course) for course in websites.live(handed)] if handed else []
        if courses and one["course"] not in courses:
            return False  # its term is over: what it said stays, and it is asked no more
        if not asked and self._apart(one["course"]):
            return False  # the user hid its course
        if not courses and self._sites_course(one["course"]) is None:
            return False  # no place lists its course any more
        now, kept = self._now(), self._sites_kept.get(key)
        wanted = websites.leads(handed, one, now) if handed else []
        had = {each["url"] for each in kept["files"]} | {each[name] for each in kept["pages"] for name in ("url", "asked") if each.get(name)}
        whole = asked or not one["tried"] or (one["state"] not in websites.LEFT_ALONE and self._ago(one["tried"]) > (websites.RETRY_SECONDS if one["state"] == websites.TROUBLE else websites.EVERY_SECONDS))
        new = [lead for lead in wanted if lead["url"] not in had and self._ago(one["failed"].get(lead["url"], "")) > websites.RETRY_SECONDS]
        if not whole and (not new or one["state"] != websites.READ):
            return False
        self._sites_busy.add(key)
        self._say()
        door = self._get or (websites.practice(now) if self.practice else None)
        got = websites.read_site(one, wanted if whole else new, now, websites.span_of(handed, one["course"]) if handed else None, door, self._sites_sleep if not self.practice else (lambda seconds: None), only=not whole)
        files = [self._keep_sheet(one, each) for each in got["files"]]
        with self._lock:
            mine = self._sites().get(key)
            if mine is None or mine["agreed"] != one["agreed"]:
                return False  # stopped, or answered for again, while it was read
            mine.update(tried=moment(now), state=got["state"], to=got["to"])
            mine["failed"] = {**{url: when for url, when in mine["failed"].items() if self._ago(when) < websites.EVERY_SECONDS}, **{url: moment(now) for url in got["failed"]}}
            if got["state"] == websites.READ:
                fresh = [each for each in files if each]
                if whole:
                    # A sheet that isn't among what is coming any more stays: its assignment still shows its questions.
                    urls = {each["url"] for each in [*got["pages"], *fresh]}
                    pages, sheets = got["pages"] + [each for each in kept["pages"] if each.get("lead") and each["url"] not in urls][-60:], fresh + [each for each in kept["files"] if not each.get("syllabus") and each["url"] not in urls][-60:]
                    mine["checked"] = moment(now)
                    read = websites.dates({"pages": got["pages"]}, now, websites.span_of(handed, one["course"]) if handed else None)
                    things, had = self._things(one["course"], read["things"], mine), mine["found"] if mine["dates"] == "yes" else []
                    # A thing on the user's list that the page still names, though its day can't be told from it any more ("extended, see the
                    # announcement"), stays there and says so: it used to leave the list with nothing said (review, 26 December 2026).
                    names = {dated.kindred(each["title"]) or each["id"] for each in things}
                    told = [{"url": each["url"], "blocks": websites.blocks(each)} for each in got["pages"] if not each.get("lead")] if had and not read["stale"] else []
                    things += [{**each, "unsure": True} for each in had if (dated.kindred(each["title"]) or each["id"]) not in names and told and dated.named_on(told, each["title"])]
                    mine["stale"], mine["found"] = read["stale"], things
                else:
                    pages, sheets = kept["pages"] + got["pages"], kept["files"] + fresh
                self._sites_kept.put(key, pages, sheets)
                self._sites_read += 1
                self._state[KEY]["checked"] = moment(now)
            self._list_sites(moment(now) if whole and got["state"] == websites.READ else "")
            self._write_file()
        return True

    def _keep_sheet(self, one: dict, sheet: dict) -> dict | None:
        """A PDF that was fetched, as a file in the app's own folder, in its course's."""
        if self._path is None:
            return None
        try:
            path = self._put_away(KEY, {"raw": sheet["raw"], "name": Path(sheet["name"]).stem, "ext": ".pdf"}, sub=self._course_dir(KEY, one["course"]).name)
        except OSError:
            return None
        return {"url": sheet["url"], "name": sheet["name"], "path": str(path), "syllabus": sheet["syllabus"]}

    def _things(self, course: str, things: list[dict], one: dict) -> list[dict]:
        """What a site lists, each with an id of its course and its name: the same thing at the next reading, whatever its day."""
        return [{"id": f"{KEY}:{''.join(course.lower().split())}:{dated.slug(thing['title'])}", **{name: thing[name] for name in ("title", "due", "time", "line", "link", "page", "how")}} for thing in things]

    # ------------------------------------------------------------ what they list

    def _site_item(self, one: dict, thing: dict) -> dict:
        day = date.fromisoformat(thing["due"])
        due = datetime.combine(day, datetime.strptime(thing["time"], "%H:%M").time()).astimezone() if thing["time"] else day
        made = item(KEY, thing["id"].split(":", 1)[1], thing["title"], due, course=one["course"], kind="", link=thing["link"] or thing["page"], term=one["term"])
        # `said`: the page's own words for it. `sheet`: it leads to a page of its own there, which a draft can be written from.
        return {**made, "said": thing["line"], **({"unsure": True} if thing.get("unsure") is True else {}), **({"of": one["of"]} if one["of"] else {}), **({"sheet": True} if thing["link"] and websites.address(thing["link"]) and urlsplit(thing["link"]).netloc == one["host"] else {})}

    def _list_sites(self, stamp: str = "") -> None:
        """The things listed from the sites whose dates the user has looked at. `stamp`: this reading's moment, for what is new or moved in it."""
        state = self._state.get(KEY)
        if state is None:
            return
        before, items = {each["id"]: each for each in state.get("items", [])}, []
        for key, one in state["sites"].items():
            for thing in one["found"] if one["dates"] == "yes" else []:
                if thing["due"] < one["from"] or thing["id"] in one["refused"] or any(each["id"] == thing["id"] for each in items):
                    continue
                made, old = {**self._site_item(one, thing), "site": key}, before.get(thing["id"])
                made["first"] = old.get("first", "") if old else stamp
                if old and stamp and self._own_day(old) != self._own_day(made):
                    made.update(moved=stamp, was=self._own_day(old))
                elif old and old.get("moved") and self._own_day(old) == self._own_day(made):
                    made.update(moved=old["moved"], was=old.get("was", ""))
                items.append(made)
        state["items"] = items
        self._keep_marks(KEY, {ident: each.get("due", "") for ident, each in before.items()}, {each["id"]: each.get("due", "") for each in items})

    @staticmethod
    def _own_day(row: dict) -> str:
        """The day a thing is due by its own place's word, whichever date the row goes by."""
        from . import _day

        own = row.get("own_due")
        return _day({**row, **own}) if own else _day(row)

    def _beyond(self, place: str, day: str) -> bool:
        """Whether a day is further ahead than a course's own place has told of: a calendar link ends four weeks on, so what a website lists
        after that can't be said to be missing there. A place read whole tells the whole term."""
        from . import CATALOG

        way = CATALOG[place].way(self._state[place].get("way")) if place in self._state else None
        return bool(way) and not way.whole and day > (self._now().astimezone().date() + timedelta(days=canvas.AHEAD_DAYS)).isoformat()

    @staticmethod
    def _by_course(rows: list[dict]) -> dict:
        """What other places list, course by course, class meetings left out: gone through for every thing of a website, at every listing."""
        from . import course_key

        out: dict[str, list] = {}
        for row in rows:
            if row.get("kind") != "event":
                out.setdefault(course_key(row.get("course", "")), []).append(row)
        return out

    def _site_match(self, one: dict, by_course: dict) -> dict | None:
        """The one thing another place lists that a website's thing is: by its name, or by its kind and number where they are written
        differently. The course site's before a hand-in site's. Never a guess between two."""
        from . import CATALOG, _same_name, _same_term, course_key

        rows = by_course.get(course_key(one["course"]), [])
        mine = [row for row in rows if _same_term(row, one, self._placed) and one["id"] not in row.get("merged", [])]
        for beside in (False, True):
            theirs = [row for row in mine if CATALOG[row["source"]].beside is beside]
            fits = [row for row in theirs if _same_name(row["title"]) == _same_name(one["title"])] or [row for row in theirs if dated.same(row["title"], one["title"], bool(row.get("due")) and self._own_day(row) == self._own_day(one))]
            if not fits:  # "Project Part 1 - Outline" there and "Part 1 - Outline" here, on one day
                fits = [row for row in theirs if row.get("due") and self._own_day(row) == self._own_day(one) and alike.alike(one["title"], row["title"], one["course"])]
            if len(fits) == 1:
                return fits[0]
        found = [row for row in rows if one["id"] in row.get("merged", [])]
        return found[0] if len(found) == 1 else None

    def _fold_sites(self, rows: list[dict], loose: list[dict]) -> tuple[list[dict], list[dict]]:
        """A website's things put on the rows other places have for them. The row keeps its own place's date, and says the website's where that
        is another day; one with no date of its own takes the website's."""
        mine = [row for row in rows if row["source"] == KEY]
        if not mine:
            return rows, loose
        rows, loose, name = [row for row in rows if row["source"] != KEY], list(loose), websites.DECLARATION.name
        by_course = self._by_course([*rows, *loose])
        for one in mine:
            match = self._site_match(one, by_course)
            if match is None or KEY in {ident.split(":", 1)[0] for ident in match.get("merged", [])}:
                if not self._beyond(one.get("of", ""), self._own_day(one)):
                    rows.append(one)
                continue
            match["also"], match["merged"] = [*match.get("also", []), name], [*match.get("merged", []), one["id"]]
            if one.get("link"):
                match["links"] = [*match.get("links", []), {"source": KEY, "link": one["link"]}]
            if not match.get("due"):
                match.update(due=one["due"], day=one["day"], said=one.get("said", ""), site_dated=True)
                loose = [row for row in loose if row is not match]
                rows.append(match)
            elif self._own_day(match) != self._own_day(one):
                match["site_due"] = {"due": one["due"], "day": one["day"]}
                if self._marks["dates"].get(match["id"]) == "site":
                    match["own_due"] = {"due": match["due"], "day": match["day"]}
                    match.update(due=one["due"], day=one["day"])
        return rows, loose

    # ------------------------------------------------------------ what they say of their course, and what they ask

    def _with_sites(self, place: str, handed):
        """What was read of a course site, with each course's own website beside it (canvas_whole._pages)."""
        mine = [(key, one) for key, one in self._sites().items() if one["of"] == place] if handed else []
        if not mine or not isinstance(handed[0], dict) or not isinstance(handed[0].get("courses"), list):
            return handed
        courses = []
        for course in handed[0]["courses"]:
            pages = [page for key, one in mine if isinstance(course, dict) and canvas_whole.course_name(course) == one["course"] and not one["stale"] for page in websites.about(one, self._sites_kept.get(key))]
            courses.append({**course, "site": pages} if pages else course)
        return ({**handed[0], "courses": courses}, *handed[1:])

    def _site_links(self, idents: list[str]) -> list[tuple[str, dict, str]]:
        """The pages and sheets some thing leads to on its course's own website: (the site's key, the site, the address)."""
        with self._lock:
            sites, items = {key: dict(one) for key, one in self._sites().items()}, {each["id"]: each for each in (self._state.get(KEY) or {}).get("items", [])}
        out = []
        for ident in idents:
            if ident.startswith(f"{KEY}:"):
                url, one = websites.address((items.get(ident) or {}).get("link", "")), sites.get((items.get(ident) or {}).get("site", ""))
                out += [(items[ident]["site"], one, url)] if one and url else []
                continue
            found = self._reading_of(ident.split(":", 1)[0])
            if found and found[2].handed and isinstance(found[2].handed[0], dict):
                for course, urls in [websites.links_of(found[2].handed[0], ident)]:
                    out += [(key, one, url) for url in urls for key, one in sites.items() if one["course"] == course and websites.on_site(url, one)]
        return out

    def _site_asks(self, idents: list[str], whole: bool) -> tuple[dict | None, dict | None]:
        """What a thing asks, from its course's own website: (what the page or sheet it leads to shows, or None; and else how things stand there:
        {"host", "state": "offered", "waiting" or "failed", "key"})."""
        links = self._site_links(idents)
        for key, one, url in links:
            told = websites.asks(one, self._sites_kept.get(key), [url], whole, read=one["checked"] or one["tried"])
            if told:
                return told, None
        for key, one, url in links:
            if websites._kind(url) and url != one["start"] and one["state"] in (websites.READ, ""):
                return None, {"host": one["host"], "key": key, "state": "failed" if url in one["failed"] else "waiting"}
        for ident in idents:  # it leads to a site the user hasn't let Noir read
            found = self._reading_of(ident.split(":", 1)[0]) if not ident.startswith(f"{KEY}:") else None
            if found and found[2].handed and isinstance(found[2].handed[0], dict):
                course, urls = websites.links_of(found[2].handed[0], ident)
                for one in self._lead_to()["sites"]:
                    if one["course"] == course and one["key"] not in self._sites() and any(websites.on_site(url, one) for url in urls):
                        return None, {"host": one["host"], "key": one["key"], "state": "offered"}
        return None, None

    def _site_brought(self, idents: list[str]) -> list[dict]:
        """A thing's own page or sheet on its course's website, for a task to work from: {"key", "name", "words", and "path" or "text"}."""
        for key, one, url in self._site_links(idents):
            told = websites.asks(one, self._sites_kept.get(key), [url], True)
            if not told:
                continue
            if told["papers"]:
                return [{"key": KEY, "name": told["papers"][0]["name"], "path": told["papers"][0]["path"], "words": 0}]
            page = next((each for each in self._sites_kept.get(key)["pages"] if url in (each["url"], each.get("asked"))), None)
            text = websites.text_of(page) if page else ""
            if not text:
                continue
            line = {"key": KEY, "name": f"{page['title']} from {one['host']}", "words": len(text.split())}
            if self._path is None:
                return [{**line, "text": text}]
            try:
                return [{**line, "path": str(self._put_away(KEY, {"text": text, "name": line["name"], "ext": ".txt"}, sub=self._course_dir(KEY, one["course"]).name))}]
            except OSError:
                raise ConnectionProblem(f"Noir couldn't keep what {one['host']} shows on this computer.") from None
        return []

