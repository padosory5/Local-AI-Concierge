"""The websites a course keeps outside its course site.

Many instructors keep the schedule, the problem sets and the syllabus on a page of their own, and the course site only
says "see the course website". The user asked for these twice (22 and 23 December 2026). Until 26 December Noir listed
such sites by name and read none.

Which site is a course's own is told by code, from what Noir has already read at the course site (`found`): a link the
course calls its website, one whose address holds the course's code, or one an assignment leads to for the work itself.
Nothing is asked of any of them until the user has said yes to that one, site by site (`Connections.sites_agree`).

What is asked then (`read_site`), once a day: the page the course leads to, the few pages that page lists on the same site
that say when or how (a schedule, the assignments, the syllabus), and the sheet or page of work that is coming. A plain
request for each, one at a time, with an honest name, no cookie and no sign-in, after the site's own word on programs
(robots.txt). A page that wants a sign-in or a person, or leads on to another site, is left alone and said so. Only an
https address with a public name is ever asked, and only where that name leads to a public address: a link in a course
can't send Noir into the user's own network.

What comes back is kept on this computer and used the way the course site's own pages are: its dates are read by code
(dated.py), its syllabus says how the grade is made up and what AI may be used for (canvas_whole.py), and an assignment
that leads to a page or a PDF there shows its questions (`asks`). A page is whatever its author wrote: nothing on one is
ever done, only shown and read.
"""

from __future__ import annotations

import hashlib
import html
import ipaddress
import json
import posixpath
import re
import socket
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit

from . import asked, canvas_whole, dated, markup, questions, terms
from .shape import DONE, EXCUSED, HANDED_IN, MAX_TITLE, NOTHING, Connection, Consent, Way

KEY, PUBLIC = "websites", "public"
USER_AGENT = "NoirAgents (a student's own course reader)"
ROBOT = "NoirAgents"  # the name its rules for programs are looked up under
TIMEOUT = (6, 15)
HOPS = 4  # redirects followed on one site
REDIRECTS = (301, 302, 303, 307, 308)
PAUSE_SECONDS = 1.0  # between two requests
MOST_PAUSE = 60  # and the longest one a site's own rules for programs are taken at
EVERY_SECONDS = 20 * 3600  # how long a site is left alone after it was read
RETRY_SECONDS = 3 * 3600  # how long a sheet that couldn't be fetched, or a site that couldn't be reached, waits
MOST_PAGES = 8  # pages of one site read beside the one the course leads to
MOST_SHEETS = 8  # sheets and pages of work fetched at one reading of a site
MOST_SITES = 24
MAX_PAGE_BYTES = 3_000_000
MAX_SHEET_BYTES = 30_000_000
COMING_DAYS = 21  # work due this far ahead has its sheet fetched, as at the course site
BACK_DAYS = 14
TERM_DAYS = 140  # how long after a term begins a date on a site can still be of it
BEFORE_DAYS = 14

READ, SIGN_IN, CLOSED, PERSON, MOVED, GONE, EMPTY, TROUBLE, PRIVATE = "read", "signin", "closed", "person", "moved", "gone", "empty", "trouble", "private"
SAYS = {
    READ: "Noir reads it about once a day while it is open.",
    SIGN_IN: "It wants a sign-in of its own, so Noir leaves it to you.",
    CLOSED: "It asks programs not to read it, so Noir doesn't.",
    PERSON: "It asks for a person, so Noir leaves it to you.",
    MOVED: "It now leads to {to}, which you haven't said Noir may read.",
    GONE: "The page your course links to isn't there any more.",
    EMPTY: "Noir found no words on its page: it is drawn by a script, which Noir doesn't run.",
    TROUBLE: "It couldn't be reached just now. Noir will try again.",
    PRIVATE: "Its address leads into a private network, so Noir doesn't go there.",
}
LEFT_ALONE = (SIGN_IN, CLOSED, PERSON, PRIVATE)  # not asked again until the user asks

# Sites of a kind that wants a sign-in, or whose terms keep programs out: named, never read. By the end of the host.
SHUT = {
    "publisher homework": ("webassign.net", "mylabmastering.com", "pearson.com", "pearsoncmg.com", "mathxl.com", "mymathlab.com", "cengage.com", "mheducation.com", "mheonline.com", "wileyplus.com", "wiley.com", "macmillanlearning.com",
                           "saplinglearning.com", "aleks.com", "zybooks.com", "vhlcentral.com", "knewton.com", "lumenlearning.com", "myopenmath.com", "edfinity.com", "expertta.com", "learnsmart.com", "wwnorton.com", "deltamath.com"),
    "a class discussion board": ("piazza.com", "edstem.org", "campuswire.com", "discord.com", "discord.gg", "slack.com", "groupme.com"),
    "answers in class": ("iclicker.com", "pollev.com", "polleverywhere.com", "tophat.com", "kahoot.it", "kahoot.com", "mentimeter.com", "menti.com"),
    "a shared reading": ("perusall.com", "hypothes.is"),
    "where work is checked": ("turnitin.com", "crowdmark.com", "codio.com", "prairielearn.com", "prairielearn.org", "hackerrank.com"),
}
# Where code is run in the browser: always behind a sign-in, whatever its address says of the course.
SHUT_HOSTS = {"where code is run": re.compile(r"(?i)^(?:[\w-]*jupyter[\w-]*|rstudio|posit|notebooks?|datahub)\.|^colab\.research\.google\.com$|(?:^|\.)(?:replit\.com|datacamp\.com|deepnote\.com)$")}
SHUT_NAMES = re.compile(r"(?i)\b(?:mylab|mastering(?: \w+)?|webassign|cengage|mindtap|mcgraw|connect math|wileyplus|achieve|sapling|aleks|zybooks|piazza|ed discussion|iclicker|top ?hat|perusall|webwork)\b")
# Not a course's website, whatever a link calls it: places people meet, watch, share files or look things up; and the places Noir reaches its own way.
ELSEWHERE = ("youtube.com", "youtu.be", "vimeo.com", "zoom.us", "teams.microsoft.com", "webex.com", "meet.google.com", "docs.google.com", "drive.google.com", "forms.gle", "calendar.google.com", "calendly.com", "dropbox.com", "box.com", "sharepoint.com",
             "onedrive.live.com", "1drv.ms", "office.com", "notion.so", "notion.site", "github.com", "overleaf.com", "wikipedia.org", "amazon.com", "facebook.com", "instagram.com", "linkedin.com", "twitter.com", "x.com", "reddit.com", "stackoverflow.com",
             "gradescope.com", "gradescope.ca", "panopto.com", "panopto.eu", "instructure.com", "doi.org", "jstor.org", "desmos.com", "wolframalpha.com", "quizlet.com", "chegg.com", "coursehero.com", "khanacademy.org")
# An address of the school's that names the course and isn't its website: a catalogue, a bookshop, a library's guide, a form to grade the teaching.
NOT_OWN = re.compile(r"(?i)catalog|crscat|timeschd|registrar|registration|bookstore|textbook|evaluation|eval[su]?\b|library|\blib\.|libguides|enroll|advising|disability|accessib")
OWN_WORDS = re.compile(r"(?i)\b(?:course|class|our)(?:'s)?\s+(?:own\s+)?(?:web\s?-?\s?(?:site|page)|home\s?-?\s?page|site|page|schedule|calendar)\b|^\W*(?:web\s?site|course home)\W*$|\b(?:web\s?site|web\s?page|home\s?page)\s+(?:for|of)\s+(?:the|this|our)\s+(?:course|class)\b|강의 ?(?:홈페이지|웹사이트)")
TASKY = re.compile(r"(?i)\bhandouts?\b|\bprompts?\b|\bquestions?\b|\bproblems?\b|\binstructions\b|\bhere\b")
TASKY_PATH = re.compile(r"(?i)(?:^|[/_.\-])(?:hw|homework|pset|ps|problem[_-]?set|assignment|asst|lab|project|worksheet|ws|handout|essay|prompt)s?[_-]?\d{0,2}(?:$|[/_.\-])")
# What a page has to be called to be read beside the one the course leads to, the likeliest first.
WORTH = tuple((points, re.compile(words)) for points, words in (
    (5, r"(?i)syllab|강의 ?계획"), (4, r"(?i)\b(?:schedule|calendar|timeline|timetable|due dates|deadlines|weekly plan)\b"),
    (4, r"(?i)\b(?:assignments?|homeworks?|hws?|problem sets?|psets?|labs|projects|coursework|essays|papers)\b"),
    (3, r"(?i)\b(?:grading|grades|polic(?:y|ies)|course info(?:rmation)?|about(?: the course)?|logistics|administrivia|overview|expectations)\b"), (2, r"(?i)\b(?:exams?|quizzes|midterms?|tests)\b")))
A_PAGE = re.compile(r"(?i)^(?:html?|php|aspx?|jsp|shtml|xhtml|cgi)$")
LOGIN = re.compile(r"(?i)log[-_]?in|sign[-_]?in|\bsso\b|shibboleth|/idp/|\bcas\b|\bsaml|\boauth|\bauth\b|weblogin|netid|microsoftonline|okta\.com|duosecurity")
PERSON_CHECKS = ("captcha", "cf-challenge", "are you a robot", "are you human", "verify you are human", "verifying you are human", "unusual traffic")
NEVER_PUBLIC = {"local", "internal", "intranet", "lan", "home", "corp", "private", "localhost", "localdomain", "arpa", "invalid", "onion", "test"}
DOTS = re.compile(r"(?i)/(?:\.|%2e){1,2}(?=/|$)")
HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+")
NOT_KEPT_STARTS = re.compile(r"<(script|style|svg|noscript|template)\b|<!--")
TOP_CHARS = 60_000  # of a page: where its title and its base are
A_SIGN_IN_WORDS = 120  # a page with a password box and fewer words than this is a sign-in page
WHOLE_SECONDS = 60  # all of one request, however slowly it comes

CONSENT = Consent(
    title="Let Noir read your courses' own websites?",
    told=(("What it reads:", "the page your course leads to, and the course pages and PDFs there that it lists or an assignment links to. Once a day while Noir is open."),
          ("What leaves this computer:", "a plain request for each page. Never your name, and never a sign-in."),
          ("What it never does:", "sign in, fill anything in, or go to a site you haven't ticked. A site that asks programs to stay out is left alone.")),
    warning="", agree="", go="Read them", waiting="")

DECLARATION = Connection(
    key=KEY, name="Course website", about="The websites your courses keep outside your course site: their schedules, problem sets and syllabuses.",
    leaves="A plain request for each page goes to the site you said yes to. Nothing about you goes with it.", beside=True,
    ways=(Way(key=PUBLIC, label="Public pages", about="Noir finds them in what it has read of your courses.", reads="The pages and PDFs each site shows anyone.", settings=(), gives=False, consent=CONSENT, news=True),))


# ---------------------------------------------------------------- which address may be asked


def address(link) -> str:
    """A link as the address Noir would ask, or nothing for one it never asks: https, a public host's name, no name or password in it, no
    port of its own. A link written with http is asked by https or not at all."""
    try:
        parts = urlsplit(str(link or "").strip())
        host, port = (parts.hostname or "").lower().rstrip("."), parts.port
    except ValueError:
        return ""
    if parts.scheme.lower() not in ("http", "https") or parts.username or parts.password or port not in (None, 443 if parts.scheme.lower() == "https" else 80):
        return ""
    if not HOST.fullmatch(host) or len(host) > 200 or host.rsplit(".", 1)[-1] in NEVER_PUBLIC or host.rsplit(".", 1)[-1].isdigit():
        return ""
    path = parts.path
    if DOTS.search(path):  # "/course/../private" is "/private": a site's rules are asked about the page that would really be asked for
        plain = re.sub(r"(?i)%2e", ".", path)
        path = "/" + posixpath.normpath(plain).strip("/")
        path += "/" if plain.endswith(("/", "/.", "/..")) and path != "/" else ""
    return urlunsplit(("https", host, re.sub(r"\s", "%20", path) or "/", parts.query, ""))


def _is(host: str, ends) -> bool:
    return any(host == end or host.endswith("." + end) for end in ends)


def _folder(path: str) -> str:
    """The part of a site a page is in: its folder, or the page's own path where that is one ("/math240" holds "/math240/hw")."""
    last = path.rsplit("/", 1)[-1]
    return path if path.endswith("/") else path + "/" if last and "." not in last else path[: len(path) - len(last)] or "/"


def _code(course: dict) -> re.Pattern | None:
    """The course's code as an address may hold it: "math240", "math-240", "math_240"; never "math2401"."""
    found = re.search(r"([^\W\d_][^\d]*?)[\s_-]*(\d{2,4})", canvas_whole.course_name(course))
    letters = re.sub(r"[^a-z]", "", found.group(1).lower()) if found else ""
    return re.compile(rf"(?<![a-z]){'[ ._-]?'.join(letters)}[ ._-]*{found.group(2)}(?!\d)") if len(letters) >= 2 else None


def _root(link: str, code) -> str:
    """Where on its host a course's website lives: down to the piece of the path that holds the course's code, else the page's folder."""
    parts = urlsplit(link)
    if code and code.search(parts.netloc):
        return "/"
    pieces = parts.path.split("/")
    for at, piece in enumerate(pieces):
        if code and code.search(unquote(piece).lower()) and (at + 1 < len(pieces) or "." not in piece):
            return "/".join(pieces[: at + 1]) + "/"
    return _folder(parts.path)


def _common(roots: list[str]) -> str:
    pieces = [root.strip("/").split("/") for root in roots]
    shared = []
    for step in zip(*pieces):
        if len(set(step)) > 1:
            break
        shared.append(step[0])
    return "/" + "/".join(piece for piece in shared if piece) + ("/" if any(shared) else "")


def on_site(link: str, site: dict) -> bool:
    """Whether an address is on a site and in the part of it that is the course's."""
    parts = urlsplit(link)
    return parts.netloc == site["host"] and (parts.path + "/").startswith(site["root"])


# ---------------------------------------------------------------- the sites a course leads to


def _links(blocks: list[dict]) -> list[tuple[str, str]]:
    """The links a page shows, each (its words, where it leads)."""
    out = []
    for block in markup.without_hidden(blocks):
        for runs in ([cell for row in block.get("rows", []) for cell in row] if block.get("kind") == markup.TABLE else [block.get("runs", [])]):
            out += [(" ".join(run["t"].split())[:MAX_TITLE], run["href"]) for run in runs if run.get("href") and not run.get("img")]
    return out


def _of_course(course: dict, base: str) -> list[dict]:
    """Every link of one course that leaves its course site: {"words", "url", "where" ("home", "syllabus", "page", "module", "assignment"), "id"}."""
    out, home = [], urlsplit(base).netloc

    def add(words, href, where, ident=""):
        url = address(href)
        if url and urlsplit(url).netloc != home:
            out.append({"words": words, "url": url, "where": where, "id": ident})

    for words, href in _links(markup.blocks_of(course.get("syllabus") if isinstance(course.get("syllabus"), str) else "", base)):
        add(words, href, "syllabus")
    for page in [page for page in canvas_whole._pages(course) if not page["host"]]:
        for words, href in _links(markup.blocks_of(page["body"], base)):
            add(words, href, "home" if page["front"] else "page")
    for module in course.get("modules") if isinstance(course.get("modules"), list) else []:
        for one in (module.get("items") if isinstance(module.get("items"), list) else []) if isinstance(module, dict) else []:
            if isinstance(one, dict) and isinstance(one.get("external_url"), str):
                add(canvas_whole._text(one.get("title"), MAX_TITLE), one["external_url"], "module")
    for tab in course.get("tabs") if isinstance(course.get("tabs"), list) else []:
        if isinstance(tab, dict) and tab.get("type") == "external" and tab.get("hidden") is not True:
            add(canvas_whole._text(tab.get("label"), MAX_TITLE), tab.get("html_url"), "home")
    for _, one in canvas_whole._assignments(course):
        ident = f"{canvas_whole.KEY}:assignment:{canvas_whole._id(one['id'])}"
        for words, href in _links(markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", base)):
            add(words, href, "assignment", ident)
        if isinstance(one.get("tool"), str):
            add(canvas_whole._text(one.get("name")), one["tool"], "tool", ident)
    return out


def _is_home(url: str) -> bool:
    """Whether an address is a page of a site, and not a sheet on it: a folder's, or one that names no file."""
    last = urlsplit(url).path.rsplit("/", 1)[-1]
    return not last or "." not in last or last.lower().startswith(("index.", "home.", "default."))


HOW = {"home": "its home page in {place} leads there", "syllabus": "its syllabus leads there", "module": "its materials lead there", "page": "one of its pages leads there"}


def live(handed) -> list[dict]:
    """The courses a reading holds the work of that aren't over."""
    return [course for course in canvas_whole._courses(handed) if course.get("skipped") != canvas_whole.PAST and course.get("over") is not True and canvas_whole.course_name(course)]


def found(handed, place: str = "") -> dict:
    """The websites outside its course site each course leads to: {"sites": those Noir could read, each {"key", "course", "term", "host",
    "root", "start", "how"}, "shut": those it leaves alone, each {"course", "host", "what"}}."""
    sites, shut, base = [], [], canvas_whole.site_of(handed)
    for course in live(handed):
        name, code, term = canvas_whole.course_name(course), _code(course), canvas_whole.term_of(course)
        links = _of_course(course, base)
        had = set()
        for link in links:
            host = urlsplit(link["url"]).netloc
            what = next((what for what, ends in SHUT.items() if _is(host, ends)), "") or next((what for what, names in SHUT_HOSTS.items() if names.search(host)), "") or ("publisher homework" if link["where"] == "tool" and SHUT_NAMES.search(link["words"]) else "")
            if what and host not in had:
                had.add(host)
                shut.append({"course": name, "host": host, "what": what})
        by_host: dict[str, list] = {}
        for link in links:
            parts = urlsplit(link["url"])
            if link["where"] == "tool" or parts.netloc in had or _is(parts.netloc, ELSEWHERE) or NOT_OWN.search(parts.netloc + parts.path) or NOT_OWN.search(link["words"]):
                continue
            by_code = bool(code and code.search(unquote(parts.netloc + parts.path).lower()))
            own = by_code or bool(OWN_WORDS.search(link["words"]))
            leads = link["where"] == "assignment" and (own or bool(dated.WORK.search(link["words"]) or TASKY_PATH.search(parts.path) or (TASKY.search(link["words"]) and parts.path.lower().endswith(".pdf"))))
            if own or leads:
                by_host.setdefault(parts.netloc, []).append({**link, "own": own, "leads": leads, "code": by_code})
        for host, mine in by_host.items():
            own = [link for link in mine if link["own"] and link["where"] != "assignment"]
            # The page to start from: one the course calls its website before one only its address names, and of those the shortest address.
            start = min(own, key=lambda link: (not OWN_WORDS.search(link["words"]), ["home", "syllabus", "module", "page"].index(link["where"]), len(link["url"]))) if own else None
            leading = {link["id"] for link in mine if link["leads"]}
            if start is None:
                # Its own page may be named nowhere but in its assignments ("Visit the course website for the writeup: ..."): of the addresses
                # there that hold the course's code, the shortest that is a page and no file. Without one the user's yes read nothing.
                pages = [link for link in mine if link["code"] and _is_home(link["url"])]
                start = min(pages, key=lambda link: len(link["url"])) if pages else None
            if not start and not leading:
                continue
            how = HOW[start["where"]].format(place=place or "the course site") if start and start["where"] in HOW else f"{len(leading)} assignment{'s lead' if len(leading) != 1 else ' leads'} there"
            sites.append({"key": f"{''.join(name.lower().split())}@{host}", "course": name, "term": term["name"] if term else "", "host": host, "root": _common([_root(link["url"], code) for link in mine]),
                          "start": start["url"] if start else "", "how": how})
    return {"sites": sites[:MOST_SITES], "shut": shut[:MOST_SITES]}


def span_of(handed, name: str) -> tuple[date, date] | None:
    """The days a course's own dates fall in, by its term, or nothing where no term says."""
    course = next((one for one in live(handed) if canvas_whole.course_name(one) == name), None)
    term = canvas_whole.term_of(course) if course else None
    begins = terms.begins(term["name"], term.get("start") or "") if term else None
    return (begins.date() - timedelta(days=BEFORE_DAYS), begins.date() + timedelta(days=TERM_DAYS)) if begins else None


def leads(handed, site: dict, now: datetime) -> list[dict]:
    """The addresses on a site that work still to hand in leads to, what is due soonest first: {"url", "name"}."""
    first, last = now - timedelta(days=BACK_DAYS), now + timedelta(days=COMING_DAYS)
    base, out = canvas_whole.site_of(handed), []
    for course in live(handed):
        if canvas_whole.course_name(course) != site["course"]:
            continue
        for _, one in canvas_whole._assignments(course):
            due = canvas_whole._when(one.get("due_at"))
            if due is None or not first <= due <= last or canvas_whole._state(one) in (HANDED_IN, EXCUSED, DONE, NOTHING):
                continue
            for words, href in _links(markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", base)):
                url = address(href)
                if url and on_site(url, site):
                    out.append((due, {"url": url, "name": canvas_whole._text(one.get("name")) or words}))
    had: set[str] = set()
    return [lead for _, lead in sorted(out, key=lambda pair: pair[0]) if not (lead["url"] in had or had.add(lead["url"]))]


# ---------------------------------------------------------------- asking a site


class Shut(Exception):
    """A site that isn't read: how it stands, and where it leads on to."""

    def __init__(self, state: str, to: str = ""):
        super().__init__(state)
        self.state, self.to = state, to


class Got:
    def __init__(self, status: int, headers: dict, body: bytes):
        self.status, self.headers, self.body = status, {str(name).lower(): str(value) for name, value in dict(headers or {}).items()}, body


def _public(host: str) -> bool:
    """Whether a host's name leads to public addresses, every one of them."""
    try:
        told = {info[4][0] for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
        found = [ipaddress.ip_address(one.split("%")[0]) for one in told]
    except (OSError, ValueError):
        raise Shut(TROUBLE) from None
    return bool(found) and all((getattr(one, "ipv4_mapped", None) or one).is_global for one in found)


def _ask(url: str, headers: dict, most: int) -> Got:
    """One plain request to the internet: no redirect followed, no cookie kept, no sign-in a file on this computer may hold for the site.
    All of it within `WHOLE_SECONDS`: a site that sends a few bytes every second is never late by any other clock, and one of them held up
    every other site's reading until Noir was closed (review, 26 December 2026)."""
    said: list = []

    def go() -> None:
        try:
            said.append(_ask_once(url, headers, most))
        except BaseException as trouble:  # noqa: BLE001 - handed over to whoever waits
            said.append(trouble)

    asking = threading.Thread(target=go, name="noir-website", daemon=True)
    asking.start()
    asking.join(WHOLE_SECONDS)
    if not said:
        raise Shut(TROUBLE)
    if isinstance(said[0], BaseException):
        raise said[0]
    return said[0]


def _ask_once(url: str, headers: dict, most: int) -> Got:
    import requests

    if not _public(urlsplit(url).hostname or ""):
        raise Shut(PRIVATE)
    try:
        with requests.get(url, headers=headers, timeout=TIMEOUT, allow_redirects=False, stream=True, auth=lambda request: request) as reply:
            sock = getattr(getattr(reply.raw, "_connection", None), "sock", None)
            if sock is not None and not requests.utils.get_environ_proxies(url):
                try:  # where it really answered from: a name can lead somewhere else the second time it is looked up
                    peer = ipaddress.ip_address(sock.getpeername()[0].split("%")[0])
                except (OSError, ValueError, TypeError):
                    peer = None
                if peer is not None and not (getattr(peer, "ipv4_mapped", None) or peer).is_global:
                    raise Shut(PRIVATE)
            body = b""
            for piece in reply.iter_content(65536):
                body += piece
                if len(body) > most:
                    return Got(413, reply.headers, b"")
            return Got(reply.status_code, reply.headers, body)
    except requests.RequestException:
        raise Shut(TROUBLE) from None


def _kin(one: str, other: str) -> bool:
    """Whether two hosts are one site's: "www.math.college.edu" and "math.college.edu"."""
    return one == other or one.endswith("." + other) or other.endswith("." + one)


class Rules:
    """A site's word on programs (robots.txt), read by the rules it is written by (RFC 9309): the lines of every group for this program, else
    of every group for all, the longest that fits deciding, "allow" where two are as long, "*" for anything and "$" for the end. Python's own
    reader takes the first that fits and knows neither sign: it read sites that say "Disallow: /*" as open."""

    def __init__(self, text: str, agent: str):
        groups: list[tuple[list[str], list[tuple[bool, str]], list[float]]] = []
        fresh = True
        for line in text.lstrip("\ufeff").splitlines():
            name, colon, value = line.split("#", 1)[0].partition(":")
            name, value = name.strip().lower(), value.strip()
            if not colon:
                continue
            if name == "user-agent":
                if fresh or not groups or groups[-1][1] or groups[-1][2]:
                    groups.append(([], [], []))
                    fresh = False
                groups[-1][0].append(value.lower())
            elif name in ("allow", "disallow") and groups and value:
                groups[-1][1].append((name == "allow", value))
            elif name == "disallow" and groups:
                groups[-1][1].append((True, ""))  # "Disallow:" with nothing after it closes nothing, and opens nothing another line closes
            elif name == "crawl-delay" and groups:
                try:
                    groups[-1][2].append(float(value))
                except ValueError:
                    pass
        mine = [one for one in groups if any(each != "*" and each and each in agent.lower() for each in one[0])] or [one for one in groups if "*" in one[0]]
        self._lines = [each for one in mine for each in one[1] if each[1]]
        self.delay = max([each for one in mine for each in one[2] if each >= 0], default=0.0)

    @staticmethod
    def _norm(path: str) -> str:
        """A path with its letters written one way, whichever of them the site or the rule writes as "%..."."""
        return quote(unquote(path), safe="/*$?&=;:@!'()+,~-._%")

    def allows(self, url: str) -> bool:
        parts = urlsplit(url)
        path = self._norm((parts.path or "/") + (f"?{parts.query}" if parts.query else ""))
        best = (0, True)
        for yes, rule in self._lines[:2000]:
            rule = self._norm(rule if rule.startswith(("/", "*")) else "/" + rule)
            ends, bare = rule.endswith("$"), rule.rstrip("$")
            at, fits = 0, True
            pieces = bare.split("*")
            for nth, piece in enumerate(pieces):  # piece by piece, so a rule of many "*" takes no longer than its length
                found = path.find(piece, at) if nth else (0 if path.startswith(piece) else -1)
                if nth and nth == len(pieces) - 1 and ends and piece:
                    found = len(path) - len(piece) if path.endswith(piece) and len(path) - len(piece) >= at else -1
                if found < 0:
                    fits = False
                    break
                at = found + len(piece)
            if fits and ends and pieces[-1] and at != len(path):
                fits = False
            if fits and (len(rule), yes) > best:
                best = (len(rule), yes)
        return best[1]


class _Site:
    """One site for one reading: its word on programs, and every request to it a while after the one before."""

    def __init__(self, host: str, door=None, sleep=time.sleep):
        self.host, self._door, self._sleep, self._asked, self._rules, self._pause = host, door, sleep, 0, None, PAUSE_SECONDS

    def _one(self, url: str, most: int, accept: str) -> Got:
        if self._asked:
            self._sleep(self._pause)
        self._asked += 1
        headers = {"User-Agent": USER_AGENT, "Accept": accept}
        if self._door is None:
            return _ask(url, headers, most)
        reply = self._door(url, headers=headers)  # a stand-in for the internet
        if reply is None:
            raise Shut(TROUBLE)
        body = reply.content if isinstance(getattr(reply, "content", None), bytes) else str(getattr(reply, "text", "") or "").encode("utf-8")
        return Got(reply.status_code, getattr(reply, "headers", {}) or {}, body)

    def _may(self, url: str) -> bool:
        if self._rules is None:
            shut, rules = False, Rules("", ROBOT)
            at = f"https://{self.host}/robots.txt"
            got = self._one(at, 500_000, "text/plain")
            for _ in range(HOPS):  # its rules may be kept at another address of its own
                to = address(urljoin(at, got.headers.get("location", ""))) if got.status in REDIRECTS else ""
                if not to or to == at:
                    break
                there = urlsplit(to)
                if there.netloc != self.host and not (there.path.endswith("/robots.txt") and _kin(there.netloc, self.host)):
                    # Not its rules at all, where it leads to a front page as anything missing there does. Rules kept at a site that has
                    # nothing to do with this one are not asked for, so what they say isn't known: it is left alone.
                    shut = there.path.endswith("/robots.txt")
                    break
                at, got = to, self._one(to, 500_000, "text/plain")
            if shut or got.status in (401, 403):
                self._rules = False
                return False
            elif got.status >= 500 or got.status == 429:
                raise Shut(TROUBLE)
            else:
                text = got.body.decode("utf-8", "replace") if got.status == 200 else ""
                rules = Rules("" if "<html" in text[:400].lower() else text, ROBOT)
                self._pause = max(PAUSE_SECONDS, min(rules.delay, MOST_PAUSE))  # as far apart as it asks for
            self._rules = rules
        return bool(self._rules) and self._rules.allows(url)

    def get(self, url: str, most: int = MAX_PAGE_BYTES) -> tuple[str, Got]:
        """One page or file of this site: (the address it was really at, what came). Shut where it is not to be had."""
        for _ in range(HOPS + 1):
            if not self._may(url):
                raise Shut(CLOSED)
            got = self._one(url, most, "text/html,application/pdf;q=0.9,text/plain;q=0.5")
            if got.status in REDIRECTS:
                to = address(urljoin(url, got.headers.get("location", "")))
                if not to:
                    raise Shut(SIGN_IN if LOGIN.search(got.headers.get("location", "")) else GONE)
                if LOGIN.search(to) and not LOGIN.search(url):
                    raise Shut(SIGN_IN)
                if urlsplit(to).netloc != self.host:
                    raise Shut(MOVED, to)
                if to == url:
                    raise Shut(TROUBLE)
                url = to
                continue
            text = got.body[:40_000].decode("utf-8", "replace").lower() if "pdf" not in got.headers.get("content-type", "") else ""
            if got.status in (403, 429, 503) and any(sign in text for sign in PERSON_CHECKS):
                raise Shut(PERSON)
            if got.status in (401, 403, 407):
                raise Shut(SIGN_IN)
            if got.status in (404, 410):
                raise Shut(GONE)
            if got.status != 200:
                raise Shut(TROUBLE)
            return url, got
        raise Shut(TROUBLE)


def _text(got: Got) -> str:
    named = re.search(r"charset=[\"']?([\w-]+)", got.headers.get("content-type", ""), re.I) or re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", got.body[:4000], re.I)
    name = named.group(1) if named else "utf-8"
    try:
        return got.body.decode(name.decode("ascii") if isinstance(name, bytes) else name, "replace")
    except (LookupError, UnicodeDecodeError):
        return got.body.decode("utf-8", "replace")


def _lean(text: str) -> str:
    """A page's markup less what no reader sees: its scripts, styles, drawings and comments. Gone through once from its start to its end:
    a tag nobody closes is taken out by itself, and what it would have closed is not looked for again from every other one."""
    low, out, at, never = text.lower(), [], 0, set()
    if len(low) != len(text):
        low = "".join(one.lower() if len(one.lower()) == 1 else one for one in text)
    while True:
        found = NOT_KEPT_STARTS.search(low, at)
        if not found:
            out.append(text[at:])
            return " ".join(out)
        out.append(text[at:found.start()])
        name = found.group(1)
        opens_to = low.find(">", found.end()) if name else -1
        if name and opens_to > 0 and low[opens_to - 1] == "/" and name in ("script", "style"):
            at = opens_to + 1
            continue
        end = -1 if (name or "!") in never else low.find(f"</{name}" if name else "-->", found.end())
        if end < 0:
            never.add(name or "!")
            at = found.end()
            if name:  # its own tag goes, and what follows it stays
                stop = low.find("<", found.end())
                at = opens_to + 1 if opens_to >= 0 and (stop < 0 or opens_to < stop) else found.end()
            continue
        close = low.find(">", end)
        at = close + 1 if close >= 0 else len(text)


def _page(url: str, got: Got, words: str = "") -> dict:
    """A page as it is kept: where it was, what it is called, and its markup without the parts no reader sees."""
    text = _text(got)
    top = text[:TOP_CHARS]
    title = re.search(r"(?is)<title[^<>]*>([^<]*)", top)
    base = re.search(r"(?i)<base\b[^<>]*\bhref=[\"']?([^\"'\s<>]+)", top)
    inside = address(urljoin(url, html.unescape(base.group(1)))) if base else ""
    body = _lean(text)
    if any(re.search(r"(?i)type=[\"']?password", tag) for tag in re.findall(r"(?i)<input\b[^<>]*", body)) and len(re.sub(r"<[^<>]*>", " ", body).split()) < A_SIGN_IN_WORDS:
        raise Shut(SIGN_IN)  # (a course's own page may have a sign-in box in its corner, and much else to say)
    named = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", title.group(1))).split()) if title else ""
    return {"url": url, "title": (words or named or "its page")[:160], "body": body[: markup.MAX_MARKUP], "base": inside if inside and urlsplit(inside).netloc == urlsplit(url).netloc else url}


def _is_pdf(url: str, got: Got) -> bool:
    return got.body[:5] == b"%PDF-"


def blocks(page: dict) -> list[dict]:
    return markup.blocks_of(page.get("body", ""), page.get("base") or page.get("url", ""))


def _kind(url: str) -> str:
    """What an address is of, by its ending: "page", "pdf", or "" for a file Noir doesn't read there."""
    last = urlsplit(url).path.rsplit("/", 1)[-1]
    end = last.rsplit(".", 1)[-1].lower() if "." in last else ""
    return "pdf" if end == "pdf" else "page" if not end or A_PAGE.match(end) else ""


def worth(pages: list[dict], site: dict, had: set) -> list[tuple[str, str]]:
    """The pages of a site to read beside the first, the likeliest to say when or how first: (its words, its address)."""
    found: dict[str, tuple] = {}
    for page in pages:
        for words, href in _links(blocks(page)):
            url = address(href)
            if not url or url in had or not on_site(url, site) or dated.kindred(words) or NOT_OWN.search(words):
                continue
            points = max((points for points, named in WORTH if named.search(words)), default=0)
            if points and _kind(url) and url not in found:
                found[url] = (-points, len(found), words, url)
    return [(words, url) for _, _, words, url in sorted(found.values())]


def read_site(site: dict, wanted: list[dict], now: datetime, span=None, door=None, sleep=time.sleep, only: bool = False) -> dict:
    """Read one site the user said yes to: {"state", "to", "pages": each {"url", "title", "body", "base", "lead"}, "files": each {"url", "name",
    "raw", "syllabus"}, "failed": the sheets that couldn't be had}. `wanted`: what work that is coming leads to there. `only`: those alone, the
    rest having been read today."""
    asker = _Site(site["host"], door, sleep)
    out: dict = {"state": READ, "to": "", "pages": [], "files": [], "failed": []}
    had: set[str] = set()

    def fetch(url: str, words: str, lead: bool) -> None:
        at, got = asker.get(url, MAX_SHEET_BYTES if _kind(url) == "pdf" else MAX_PAGE_BYTES)
        had.update((url, at))
        if _is_pdf(at, got):
            name = words if words and not lead else unquote(urlsplit(at).path.rsplit("/", 1)[-1]) or words
            out["files"].append({"url": url, "name": (name if name.lower().endswith(".pdf") else f"{name}.pdf")[:MAX_TITLE], "raw": got.body, "syllabus": not lead})
            return
        if "html" not in got.headers.get("content-type", "html") and "text/plain" not in got.headers.get("content-type", ""):
            raise Shut(GONE)
        out["pages"].append({**_page(at, got, words), "asked": url, "lead": lead})

    try:
        if site["start"] and not only:
            fetch(site["start"], "", False)
            if out["pages"] and not markup.text_of(blocks(out["pages"][0])).split():
                raise Shut(EMPTY)
            for words, url in worth(out["pages"], site, had)[:MOST_PAGES]:
                if _kind(url) == "pdf" and not WORTH[0][1].search(words):
                    continue  # of the files, only the syllabus is read for what it says of the course
                try:
                    fetch(url, words, False)
                except Shut as trouble:
                    if trouble.state in (TROUBLE, PERSON):
                        raise  # the site itself is in trouble: what it said before stands
        today = now.astimezone().date()
        near = [thing for thing in dates(out, now, span)["things"] if today - timedelta(days=BACK_DAYS) <= date.fromisoformat(thing["due"]) <= today + timedelta(days=COMING_DAYS)]
        sheets = [*wanted, *[{"url": address(thing["link"]), "name": thing["title"]} for thing in near if thing["link"]]]
        for sheet in [sheet for sheet in sheets if sheet["url"] and sheet["url"] not in had and on_site(sheet["url"], site) and _kind(sheet["url"])][:MOST_SHEETS]:
            if sheet["url"] in had:
                continue
            try:
                fetch(sheet["url"], sheet["name"], True)
            except Shut as trouble:
                if not out["pages"] and not out["files"] and trouble.state != GONE:
                    raise
                out["failed"].append(sheet["url"])
    except Shut as trouble:
        return {**out, "state": trouble.state, "to": trouble.to}
    return out


# ---------------------------------------------------------------- what was read, kept on this computer


class Kept:
    """What was read of each site, one file for each, in the app's own folder; in memory for a practice run."""

    def __init__(self, folder: Path | None):
        self._folder, self._held = folder, {}

    def _file(self, key: str) -> Path:
        """Each site's own file. Where its name can't be written in plain letters it carries a mark of the whole of it: two courses named in
        another script were one file, and one course showed the other's syllabus."""
        low = key.lower()
        plain = re.sub(r"[^a-z0-9.@-]+", "_", low)
        return self._folder / ((plain if plain == low and len(plain) <= 120 else f"{plain[:100]}-{hashlib.sha256(low.encode('utf-8')).hexdigest()[:12]}") + ".json")

    def get(self, key: str) -> dict:
        if key not in self._held:
            told = None
            if self._folder is not None:
                try:
                    told = json.loads(self._file(key).read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    told = None
            self._held[key] = self._sound(told)
        return self._held[key]

    @staticmethod
    def _sound(told) -> dict:
        """A reading as kept: anything else in a file changed by hand is passed over."""
        rows = lambda name, needs: [one for one in told[name] if isinstance(one, dict) and all(isinstance(one.get(each), str) for each in needs)] if isinstance(told, dict) and isinstance(told.get(name), list) else []  # noqa: E731
        return {"pages": rows("pages", ("url", "title", "body")), "files": rows("files", ("url", "name", "path"))}

    def put(self, key: str, pages: list[dict], files: list[dict]) -> None:
        self._held[key] = {"pages": pages, "files": files}
        if self._folder is not None:
            self._folder.mkdir(parents=True, exist_ok=True)
            draft = self._file(key).with_suffix(".writing")
            draft.write_text(json.dumps(self._held[key]), encoding="utf-8")
            draft.replace(self._file(key))

    def drop(self, key: str) -> None:
        self._held.pop(key, None)
        if self._folder is not None:
            try:
                self._file(key).unlink(missing_ok=True)
            except OSError:
                pass


def dates(kept: dict, now: datetime, span=None) -> dict:
    """What a site's own pages say is due (dated.read). A sheet of work is read for no dates: the schedule is what says when."""
    return dated.read([{"url": page["url"], "title": page.get("title", ""), "blocks": blocks(page)} for page in kept["pages"] if not page.get("lead")], now, span)


def about(site: dict, kept: dict) -> list[dict]:
    """What a site says of its course, in the shape canvas_whole reads a course's own pages in: every page but the sheets of work, and
    a syllabus that is a PDF by its words."""
    out = [{"title": page["title"], "body": page["body"], "base": page.get("base") or page["url"], "url": page["url"], "host": site["host"]} for page in kept["pages"] if not page.get("lead")]
    return out + [{"title": one["name"], "path": one["path"], "url": one["url"], "host": site["host"]} for one in kept["files"] if one.get("syllabus") is True]


def asks(site: dict, kept: dict, urls: list[str], whole: bool = False, **more) -> dict | None:
    """What the page or sheet a piece of work leads to asks, as the site shows it: the first of these addresses that was read."""
    for url in urls:
        sheet = next((one for one in kept["files"] if one["url"] == url and not one.get("syllabus")), None)
        told = asked.from_paper(sheet["name"], sheet["path"], whole, **{"place": site["host"], "link": url, **more}) if sheet else None
        if told:
            return told
        page = next((one for one in kept["pages"] if one.get("lead") and url in (one["url"], one.get("asked"))), None)
        read = blocks(page) if page else []
        shown = markup.without_hidden(read)
        if shown:
            parts = questions.split(shown) if not whole else {"intro": [], "questions": [{"label": "", "blocks": shown}], "after": [], "found": ""}
            return asked.nothing(**parts, **{"from": "page", "place": site["host"], "link": url, **more}, hidden=markup.hidden_in(read))
    return None


# ---------------------------------------------------------------- a practice run

PRACTICE_HOST = "math240.practice.example"


def practice(now: datetime):
    """A made-up course's website, answered without the internet: a home page, a schedule and one sheet."""
    today = now.astimezone().date()
    day = lambda ahead: f"{today + timedelta(days=ahead):%a %b} {(today + timedelta(days=ahead)).day}"  # noqa: E731
    pages = {
        "/": "<title>MATH 240</title><h1>MATH 240: Calculus II</h1><p>Everything for the course is here.</p><ul><li><a href=\"schedule.html\">Schedule</a></li><li><a href=\"ps11.html\">This week's sheet</a></li></ul>",
        "/schedule.html": f"<title>Schedule</title><h1>Schedule</h1><table><tr><th>Date</th><th>Topic</th><th>Due</th></tr><tr><td>{day(-7)}</td><td>Integration by parts</td><td></td></tr>"
                          f"<tr><td>{day(6)}</td><td>Series</td><td><a href=\"ps11.html\">Problem set 11</a></td></tr><tr><td>{day(9)}</td><td>Power series</td><td></td></tr><tr><td>{day(13)}</td><td>Taylor series</td><td>Problem set 12</td></tr></table>",
        "/ps11.html": "<title>Problem set 11</title><h1>Problem set 11</h1><p>Show your working. Hand it in at the start of class.</p><ol><li>Decide whether the series 1 + 1/4 + 1/9 + 1/16 + ... has a finite sum, and say which test you used.</li>"
                      "<li>Find the first three terms of the series for e<sup>x</sup>, and use them to estimate e<sup>0.1</sup>.</li><li>Explain in two sentences why a series can have terms that go to zero and still have no finite sum.</li></ol>",
    }

    class Reply:
        def __init__(self, status, text, kind="text/html; charset=utf-8"):
            self.status_code, self.text, self.headers = status, text, {"content-type": kind}

    def door(url, headers=None, params=None):
        parts = urlsplit(url)
        if parts.netloc != PRACTICE_HOST or parts.path not in pages:
            return Reply(404, "")
        return Reply(200, pages[parts.path])

    return door


def counted(kept: dict) -> int:
    """How many pages and sheets of a site were read."""
    return len(kept["pages"]) + len(kept["files"])


def links_of(handed, ident: str) -> tuple[str, list[str]]:
    """The addresses outside the course site one assignment's instructions lead to: (its course, the addresses)."""
    found = canvas_whole._find(handed, ident)
    if not found:
        return "", []
    course, _, one = found
    base = canvas_whole.site_of(handed)
    shown = _links(markup.blocks_of(one.get("description") if isinstance(one.get("description"), str) else "", base))
    return canvas_whole.course_name(course), [url for url in dict.fromkeys(address(href) for _, href in shown) if url and urlsplit(url).netloc != urlsplit(base).netloc]


def text_of(page: dict) -> str:
    """A page's words, for a task to work from. What the page hides is left out (markup.text_of) and told to the user apart (`asks`)."""
    words = markup.text_of(blocks(page))
    return f"{page['title']}\n\nFrom {page['url']}\n\n{words}" if words else ""
