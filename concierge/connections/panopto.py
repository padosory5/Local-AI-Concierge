"""Panopto, the site a school keeps its lecture recordings on: a lecture's captions, handed
to a task when the user picks the lecture.

The way in is Panopto's own, for an app a person runs for themselves: the user makes an
API client in Panopto (User Settings, API Clients), tells Noir its ID and secret, and then
signs in on Panopto's own page in their browser. Noir never sees a password. What comes
back is a code, which Noir exchanges for a pass that lasts an hour and a second one that
renews it; the renewing one goes to the computer's password store and nowhere else, and
the hour's pass is held in memory only.

Read from Panopto's own example code and the public description of its API on 20 December
2026 (github.com/Panopto/panopto-api-python-examples; /Panopto/api/v1/panoptoApi.json):
- sign-in at /Panopto/oauth2/connect/authorize, the pass from /Panopto/oauth2/connect/token,
  asked for as that example asks (the client's ID and secret in the request's body);
- GET /api/v1/sessions/{id} gives a lecture's name, length and Urls.CaptionDownloadUrl,
  which is empty when the lecture has no captions;
- GET /api/v1/auth/legacyLogin gives a cookie for a valid pass, which that download wants;
- GET /api/v1/users/me/sessions/viewed lists what the user has watched.
And read again on 24 December 2026, for each course's lectures to be found without asking:
- GET /api/v1/folders/search finds folders by words in their names;
- GET /api/v1/folders/{id}/sessions lists a folder's lectures, sorted by Name, CreatedDate, Relevance
  or UpdatedDate and nothing else (it was asked by "Date" until then, which is none of those);
- GET /api/v1/folders/{id}/children lists the folders in a folder.
Panopto's own rules (its Acceptable Use Policy, 1 February 2026) allow no way in but the interfaces it
supports: this is one, and nothing here reaches Panopto any other way.
Nothing here was tried on a real Panopto: a stand-in plays it in every test.

Code does all of it and no model sees any of it. Every request reads: nothing in Panopto is
changed. The pass, the cookie and the secret go only to the address the user gave: a
redirect is followed only there, an address a reply names for the captions is used only
when it is there too, and a lecture's link the user pastes is never itself fetched, only
read for the lecture's id. No message for the user holds a secret, a pass or a code.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlencode, urlsplit

from .shape import ADDRESS, SECRET, TEXT, Connection, ConnectionProblem, Gives, NothingThere, Reach, Setting, SignedOut, Way, moment, own_day

KEY = "panopto"
CLIENT = "client"
# Where on this computer the browser comes back to after the sign-in. The user types it into
# Panopto when they make the API client, so it can't be chosen as the app runs; it is the one
# Panopto's own example uses.
PORT = 9127
PATH = "/redirect"
CORS = "https://localhost"
SCOPE = "openid api offline_access"  # offline_access is what gets the pass that renews
TIMEOUT = 30  # seconds for one request
EARLY = 60  # seconds before a pass runs out that it is renewed
LISTED = 12  # lectures shown to pick from
HOPS = 3  # redirects followed for one download, all of them at the user's own address
FOLDER_PAGES = 4  # pages of one folder's lectures asked for
WATCHED_PAGES = 8  # pages of the watched lectures asked for, to say which folders there are
FOLDER_MOST = 120  # lectures of one folder kept up with
FOLDERS_FOUND = 40  # folders a search is asked for by name
CHILDREN = 8  # folders in a course's folder that are looked into too
NOT_LECTURES = re.compile(r"(?i)assignment|submission")  # a folder in it where students hand in recordings of their own
A_SITE = r"(?:[a-z0-9-]+\.)+panopto\.(?:com|eu)"  # how a school's Panopto is told among the links of its courses
NOT_A_SCHOOL = r"(?:www|support|community|blog|status|howtovideos\.hosted|demo\.hosted)\.panopto\.com"  # Panopto's own pages
MAX_CAPTION_BYTES = 4_000_000
MAX_NAME = 160
LOOPBACK = "127.0.0.1"  # a stand-in on this computer, the one address taken without https
GUID = re.compile(r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}")

NOT_AN_ADDRESS = "That doesn't look like a web address. It is what the address bar shows while a lecture is open, like yourschool.hosted.panopto.com."
NOT_SECURE = "Noir only connects to an address that starts with https, so nobody on the way can read what is sent."
NO_CLIENT = "Paste the Client ID that Panopto shows for the API client you made."
NO_SECRET = "Paste the Client Secret that Panopto shows for the API client you made."
UNREACHED = "Couldn't reach {host}. Check the address, and that this computer is online."
TOO_SLOW = "{host} took too long to answer. Try again in a moment."
BAD_CLIENT = "Panopto didn't accept that Client ID and Client Secret. Copy both again from API Clients in Panopto, and check there that its Client type is Server-side Web Application."
CODE_REFUSED = ("Panopto didn't accept the sign-in. Try again: the page may have waited too long. If it happens again, check in Panopto, under API Clients, "
                "that its Client type is Server-side Web Application.")
SIGN_IN_AGAIN = "Panopto no longer accepts Noir's sign-in. Sign in again on the Connections page."
NOT_LISTED = "Panopto won't list what this account has watched. Paste a lecture's link instead."
FOLDER_NOT_LISTED = "Panopto won't list that folder for this account."
NOT_A_FOLDER = "That isn't one of Panopto's folders."
NOT_ALLOWED = "Panopto says this account may not open that through an API client. You can still download the captions in Panopto and add the file."
NOT_FOUND = "Panopto has no lecture at that link for this account."
NOT_A_LECTURE = "That doesn't look like a lecture's link. Open the lecture in Panopto and copy what the address bar shows."
ANOTHER_SITE = "That link is for {there}, and Noir is connected to {host}."
NO_CAPTIONS = "“{name}” has no captions in Panopto, so there are no words to read."
CAPTIONS_REFUSED = ("Panopto wouldn't hand over the captions of “{name}”. You can still download them in Panopto, on the lecture's Captions tab, "
                    "and add the file.")
BUSY = "Panopto is answering too many requests right now. Try again in a moment."
TROUBLED = "Panopto at {host} is having trouble right now. Try again later."
MOVED = "That address sends Noir on to {to}. If that is your school's Panopto, use that address instead."
NOT_PANOPTO = "{host} answered, but not the way Panopto does. Check the address."
SIGNED_IN = "signed in"

ABOUT = "A lecture's captions, from the site your school keeps its recordings on."
LEAVES = ("Requests go to your school's Panopto and nowhere else: the sign-in, your courses' names to find their folders, the lists of lectures, and their captions. "
          "Nothing else of yours is sent to it, and nothing there is changed.")


# ---------------------------------------------------------------- the address


def address_of(text: object) -> str:
    """Where a school's Panopto is, from what the user typed or pasted: https and the host, nothing after it."""
    text = str(text or "").strip()
    if not text or re.search(r"\s", text):
        raise ConnectionProblem(NOT_AN_ADDRESS)
    parts = urlsplit(text if "://" in text else f"https://{text}")
    name = (parts.hostname or "").lower()
    if parts.scheme.lower() not in ("http", "https") or parts.username or parts.password or "." not in name:
        raise ConnectionProblem(NOT_AN_ADDRESS)
    if parts.scheme.lower() != "https" and name != LOOPBACK:
        raise ConnectionProblem(NOT_SECURE)
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}"


def _host(address: str) -> str:
    return urlsplit(str(address or "")).netloc.lower()


def _there(base: str, url: str) -> bool:
    """Whether an address is at the user's own Panopto: its scheme and host, whatever the case
    of their letters, and a path after them. Looked at as text, so no two readers of an address
    can disagree about where it leads."""
    return url[:len(base) + 1].lower() == f"{base}/"


# What a sign-in that comes to nothing most often is: the API client was made otherwise than the form says. The first real one was
# (24 December 2026, the desktop type), and nothing Panopto or Noir said named it.
PUTS_RIGHT = (f"In Panopto, open your API client (User Settings, API Clients). Its Client type must be Server-side Web Application, and its Redirect URL http://localhost:{PORT}{PATH}. "
              "If either is different, make a new one and connect with its Client ID and Client Secret.")


def redirect() -> str:
    """Where the browser comes back to, exactly as the user typed it into Panopto."""
    return f"http://localhost:{PORT}{PATH}"


def lecture_id(what: object, base: str) -> str:
    """Which lecture is meant: its id as Panopto's list gave it, or the id in a link the user
    pasted. The link itself is never fetched, and one for another site is refused."""
    what = str(what or "").strip()
    if GUID.fullmatch(what):
        return what.lower()
    if not what or re.search(r"\s", what):
        raise ConnectionProblem(NOT_A_LECTURE)
    parts = urlsplit(what if "://" in what else f"https://{what}")
    there = parts.netloc.lower()
    if not there or "." not in there:
        raise ConnectionProblem(NOT_A_LECTURE)
    if there != _host(base):
        raise ConnectionProblem(ANOTHER_SITE.format(there=there, host=_host(base)))
    named = [value for value in parse_qs(parts.query).get("id", []) if GUID.fullmatch(value.strip())]
    found = named[0].strip() if named else (GUID.search(parts.path) or [""])[0]
    if not found:
        raise ConnectionProblem(NOT_A_LECTURE)
    return found.lower()


# ---------------------------------------------------------------- asking


def _send(method: str, url: str, headers: dict | None = None, params: dict | None = None, data: dict | None = None, cookies: dict | None = None):
    """One request to the internet. A redirect is never followed by itself: where it points is looked at first."""
    import requests

    return requests.request(method, url, headers=headers or {}, params=params or {}, data=data, cookies=cookies or {}, timeout=TIMEOUT, allow_redirects=False)


def _ask(door, method: str, url: str, **more):
    """One request, with not being answered turned into words that name the host and nothing else."""
    import requests

    try:
        return (door or _send)(method, url, **more)
    except requests.Timeout:
        raise ConnectionProblem(TOO_SLOW.format(host=_host(url))) from None
    except requests.RequestException:
        raise ConnectionProblem(UNREACHED.format(host=_host(url))) from None


def _usual(reply, base: str) -> None:
    """The troubles any of Panopto's answers can have, said. 401, 403 and 404 are the asker's to say."""
    code, host = reply.status_code, _host(base)
    if 300 <= code < 400:
        to = _host(str(reply.headers.get("Location") or ""))
        raise ConnectionProblem(MOVED.format(to=to) if to and to != host else NOT_PANOPTO.format(host=host))
    if code == 429:
        raise ConnectionProblem(BUSY)
    if code >= 500:
        raise ConnectionProblem(TROUBLED.format(host=host))


def _json(reply, base: str):
    try:
        told = reply.json()
    except ValueError:
        raise ConnectionProblem(NOT_PANOPTO.format(host=_host(base))) from None
    return told


def _pass(reach: Reach, asked: dict, refused: ConnectionProblem) -> str:
    """Ask Panopto for a pass: with the code a sign-in gave, or with the pass that renews.
    The hour's pass is held in memory; what renews it is handed back, for the password store."""
    base, values = reach.values["address"], reach.values
    reply = _ask(reach.door, "POST", f"{base}/Panopto/oauth2/connect/token",
                 data=dict(asked, client_id=values.get("client", ""), client_secret=values.get("secret", "")), headers={"Accept": "application/json"})
    _usual(reply, base)
    if reply.status_code in (400, 401):
        try:
            said = str((reply.json() or {}).get("error") or "")
        except (ValueError, AttributeError):
            said = ""
        if said in ("invalid_client", "unauthorized_client") or reply.status_code == 401:
            raise ConnectionProblem(BAD_CLIENT)
        raise refused
    told = _json(reply, base) if reply.status_code == 200 else None
    if not isinstance(told, dict) or not isinstance(told.get("access_token"), str) or not told["access_token"]:
        raise ConnectionProblem(NOT_PANOPTO.format(host=_host(base)))
    try:
        lasts = max(0.0, float(told.get("expires_in") or 0))
    except (TypeError, ValueError):
        lasts = 0.0
    reach.held["token"], reach.held["until"] = told["access_token"], reach.now + timedelta(seconds=lasts)
    renews = told.get("refresh_token")
    return renews if isinstance(renews, str) else ""


def _token(reach: Reach, fresh: bool = False) -> str:
    """The pass to ask with: the one held while it lasts, else a new one from the pass that renews.
    Panopto may hand a new renewing pass each time and stop taking the old one, so a new one is kept at once."""
    held = reach.held
    if not fresh and held.get("token") and isinstance(held.get("until"), datetime) and held["until"] > reach.now + timedelta(seconds=EARLY):
        return held["token"]
    held.pop("token", None)
    renews = str(reach.values.get("refresh") or "")
    if not renews:
        raise SignedOut(SIGN_IN_AGAIN)
    new = _pass(reach, {"grant_type": "refresh_token", "refresh_token": renews}, SignedOut(SIGN_IN_AGAIN))
    if new and new != renews:
        reach.values["refresh"] = new
        reach.keep("refresh", new)
    return held["token"]


def _api(reach: Reach, path: str, params: dict | None = None, refused: str = NOT_ALLOWED, missing: str = NOT_FOUND):
    """One of Panopto's lists or records. A pass it no longer takes is renewed once and the question asked again."""
    base = reach.values["address"]
    for attempt in (0, 1):
        reply = _ask(reach.door, "GET", f"{base}/Panopto/api/v1{path}", headers={"Authorization": f"Bearer {_token(reach, fresh=bool(attempt))}", "Accept": "application/json"}, params=params or {})
        if reply.status_code != 401:
            break
    _usual(reply, base)
    if reply.status_code == 401:
        raise SignedOut(SIGN_IN_AGAIN)
    if reply.status_code == 403:  # its own answer, and no trouble: this account isn't shown it
        raise NothingThere(refused)
    if reply.status_code == 404:
        raise NothingThere(missing)
    if reply.status_code != 200:
        raise ConnectionProblem(NOT_PANOPTO.format(host=_host(base)))
    return _json(reply, base)


# ---------------------------------------------------------------- signing in


def begin(way: str, values: dict, state: str) -> dict:
    """What the user typed, tidied, and the address of Panopto's own sign-in to open for them.
    The secret is not in that address: it is only ever sent when the code is exchanged."""
    base = address_of(values.get("address"))
    client, secret = str(values.get("client") or "").strip(), str(values.get("secret") or "").strip()
    if not client or re.search(r"\s", client) or len(client) > 200:
        raise ConnectionProblem(NO_CLIENT)
    if not secret:
        raise ConnectionProblem(NO_SECRET)
    asked = {"client_id": client, "response_type": "code", "redirect_uri": redirect(), "scope": SCOPE, "state": state}
    return {"values": {"address": base, "client": client, "secret": secret}, "open": f"{base}/Panopto/oauth2/connect/authorize?{urlencode(asked)}", "port": PORT, "path": PATH}


def finish(way: str, code: str, reach: Reach) -> dict:
    """The browser came back with a code: it is exchanged for the passes, once."""
    renews = _pass(reach, {"grant_type": "authorization_code", "code": str(code or ""), "redirect_uri": redirect()}, ConnectionProblem(CODE_REFUSED))
    return {"found": SIGNED_IN, "secrets": {"refresh": renews}}


# ---------------------------------------------------------------- lectures


def _when(text) -> str:
    try:
        when = datetime.fromisoformat(str(text or "").strip().replace("Z", "+00:00"))
    except ValueError:
        return ""
    return moment(when if when.tzinfo else when.replace(tzinfo=timezone.utc))


def _lecture(row: dict) -> dict:
    """One of Panopto's sessions as a page is told of it: its id, its name, when it was and how long it is."""
    try:
        minutes = max(0, round(float(row.get("Duration") or 0) / 60))
    except (TypeError, ValueError):
        minutes = 0
    folder = row.get("FolderDetails") if isinstance(row.get("FolderDetails"), dict) else {}
    group = str(folder.get("Id") or "").lower()
    return {"id": str(row.get("Id") or "").lower(), "name": " ".join(str(row.get("Name") or "").split())[:MAX_NAME] or "(no name)",
            "when": own_day(str(row.get("Name") or ""), _when(row.get("StartTime") or row.get("CreatedDate"))), "minutes": minutes, "folder": " ".join(str(folder.get("Name") or "").split())[:MAX_NAME],
            **({"group": group} if GUID.fullmatch(group) else {})}


def _watched(reach: Reach, pages: int = 1) -> list[dict]:
    """The lectures this account has watched, the newest first: a page of Panopto's list, or page after page until one
    brings nothing new."""
    found: list[dict] = []
    for page in range(pages):
        told = _api(reach, "/users/me/sessions/viewed", {"sortField": "CreatedDate", "sortOrder": "Desc", "pageNumber": page, "includeCompleted": "true"}, refused=NOT_LISTED, missing=NOT_LISTED)
        rows = told.get("Results") if isinstance(told, dict) else None
        if not isinstance(rows, list):
            raise ConnectionProblem(NOT_PANOPTO.format(host=_host(reach.values["address"])))
        seen = {one["id"] for one in found}
        fresh = [one for one in (_lecture(row) for row in rows if isinstance(row, dict) and GUID.fullmatch(str(row.get("Id") or ""))) if one["id"] not in seen]
        found += fresh
        if not fresh:
            break
    return found


def listed(way: str, reach: Reach) -> list[dict]:
    """The lectures this account has watched, the newest first: as many as fit to pick one from."""
    return _watched(reach)[:LISTED]


def groups(way: str, reach: Reach) -> list[dict]:
    """The folders of the lectures this account has watched: where a course's lectures are kept, with how many of each were
    watched. Of everything watched, not of the few newest: with a dozen of one course's watched last, another course's
    folder was not offered, and there is no other way to name one."""
    found: dict[str, dict] = {}
    for one in _watched(reach, WATCHED_PAGES):
        if one.get("group"):
            found.setdefault(one["group"], {"id": one["group"], "name": one["folder"] or "(no name)", "count": 0})["count"] += 1
    return list(found.values())


def search(way: str, words: str, reach: Reach) -> list[dict]:
    """The folders Panopto finds by words in their names, with the folder each is in: what a course's own folder is told
    among, by its name. Only their names are read here."""
    words = " ".join(str(words or "").split())[:MAX_NAME]
    if not words:
        return []
    told = _api(reach, "/folders/search", {"searchQuery": words, "sortField": "Relevance", "sortOrder": "Asc", "pageNumber": 0}, refused=FOLDER_NOT_LISTED, missing=FOLDER_NOT_LISTED)
    rows = told.get("Results") if isinstance(told, dict) else None
    if not isinstance(rows, list):
        raise ConnectionProblem(NOT_PANOPTO.format(host=_host(reach.values["address"])))
    found: dict[str, dict] = {}
    for row in rows:
        ident = str(row.get("Id") or "").lower() if isinstance(row, dict) else ""
        if GUID.fullmatch(ident):
            above = row.get("ParentFolder") if isinstance(row.get("ParentFolder"), dict) else {}
            found.setdefault(ident, {"id": ident, "name": " ".join(str(row.get("Name") or "").split())[:MAX_NAME] or "(no name)", "parent": " ".join(str(above.get("Name") or "").split())[:MAX_NAME], "count": 0})
    return list(found.values())[:FOLDERS_FOUND]


def _in_folder(reach: Reach, group: str) -> list[dict]:
    """The lectures right in one folder, page after page, the newest first."""
    found: list[dict] = []
    for page in range(FOLDER_PAGES):
        told = _api(reach, f"/folders/{group}/sessions", {"sortField": "CreatedDate", "sortOrder": "Desc", "pageNumber": page}, refused=FOLDER_NOT_LISTED, missing=FOLDER_NOT_LISTED)
        rows = told.get("Results") if isinstance(told, dict) else None
        if not isinstance(rows, list):
            raise NothingThere(FOLDER_NOT_LISTED)
        fresh = [_lecture(row) for row in rows if isinstance(row, dict) and GUID.fullmatch(str(row.get("Id") or ""))]
        found += [one for one in fresh if one["id"] not in {each["id"] for each in found}]
        if not rows or not fresh:
            break
    return found


def _below(reach: Reach, group: str) -> list[dict]:
    """The lectures in the folders inside one: a course often keeps its sections' apart there. Not where students hand in
    recordings of their own. A folder this account isn't shown is passed by."""
    try:
        told = _api(reach, f"/folders/{group}/children", {"sortField": "Name", "sortOrder": "Asc", "pageNumber": 0}, refused=FOLDER_NOT_LISTED, missing=FOLDER_NOT_LISTED)
    except NothingThere:
        return []
    rows = told.get("Results") if isinstance(told, dict) else None
    found: list[dict] = []
    for row in [row for row in rows or [] if isinstance(row, dict) and GUID.fullmatch(str(row.get("Id") or "")) and not NOT_LECTURES.search(str(row.get("Name") or ""))][:CHILDREN]:
        try:
            found += _in_folder(reach, str(row["Id"]).lower())
        except NothingThere:
            continue
    return found


def within(way: str, group: str, reach: Reach) -> dict:
    """Every lecture in one folder and in the folders inside it, the newest first. Where Panopto won't list a folder for
    this account, the ones it has watched there, said as only some (`partly`)."""
    if not GUID.fullmatch(str(group or "")):
        raise ConnectionProblem(NOT_A_FOLDER)
    group = str(group).lower()
    found, partly = [], False
    try:
        found = _in_folder(reach, group)
        seen = {one["id"] for one in found}
        for one in _below(reach, group):
            if one["id"] not in seen:
                seen.add(one["id"])
                found.append(one)
        found.sort(key=lambda one: one["when"], reverse=True)
    except NothingThere:
        # The folder itself can't be listed by this account: what it has watched there still can. Only on Panopto's own
        # no: any trouble (a 503, an answer that took too long) was taken for that, and a whole folder was said to be
        # "only the ones you've watched".
        found, partly = [one for one in _watched(reach, WATCHED_PAGES) if one.get("group") == group], True
    return {"items": found[:FOLDER_MOST], "partly": partly}


def _words(reply) -> str:
    """What a download says, as text, to the most a lecture's captions could be."""
    raw = getattr(reply, "content", None)
    if isinstance(raw, (bytes, bytearray)):
        return bytes(raw[:MAX_CAPTION_BYTES]).decode("utf-8-sig", errors="replace")
    return str(getattr(reply, "text", "") or "")[:MAX_CAPTION_BYTES].lstrip("\ufeff")


def _captions(text: str) -> tuple[str, int]:
    """Whether a download is captions, and of which kind: ("" , 0) when it is a web page or says nothing."""
    from ..agents.files import CAPTION_TIME, captions_text

    start = text.lstrip()[:200].lower()
    if not text.strip() or start.startswith(("<!doctype", "<html", "<head", "<?xml", "{")):
        return "", 0
    timed = any(CAPTION_TIME.match(line) for line in text.splitlines()[:400])
    ext = ".vtt" if text.lstrip().upper().startswith("WEBVTT") else ".srt" if timed else ".txt"
    count = len((captions_text(text) if ext != ".txt" else text).split())
    return (ext, count) if count else ("", 0)


def _download(reach: Reach, url: str, headers: dict, cookies: dict | None = None) -> str:
    """The captions at an address Panopto named, asked for at the user's own address only.
    A redirect is followed while it stays there; one that leaves is not followed at all."""
    base = reach.values["address"]
    for _ in range(HOPS + 1):
        reply = _ask(reach.door, "GET", url, headers=headers, cookies=cookies or {})
        if not 300 <= reply.status_code < 400:
            return _words(reply) if reply.status_code == 200 else ""
        to = str(reply.headers.get("Location") or "")
        to = f"{base}{to}" if to.startswith("/") and not to.startswith("//") else to
        if not _there(base, to):
            return ""
        url = to
    return ""


def fetch(way: str, what: str, reach: Reach) -> dict:
    """One lecture's captions, as Panopto keeps them, with its name and length."""
    base = reach.values["address"]
    ident = lecture_id(what, base)
    told = _api(reach, f"/sessions/{ident}")
    if not isinstance(told, dict):
        raise ConnectionProblem(NOT_PANOPTO.format(host=_host(base)))
    one = _lecture(dict(told, Id=ident))
    urls = told.get("Urls") if isinstance(told.get("Urls"), dict) else {}
    link = str(urls.get("CaptionDownloadUrl") or "").strip()
    if not link:
        raise NothingThere(NO_CAPTIONS.format(name=one["name"]))
    link = f"{base}{link}" if link.startswith("/") and not link.startswith("//") else link
    if not _there(base, link):  # the pass goes nowhere but the address the user gave
        raise ConnectionProblem(CAPTIONS_REFUSED.format(name=one["name"]))
    # With the pass itself first; where Panopto wants its cookie for a download, with that.
    bearer = {"Authorization": f"Bearer {_token(reach)}"}
    text = _download(reach, link, bearer)
    ext, count = _captions(text)
    if not ext:
        entered = _ask(reach.door, "GET", f"{base}/Panopto/api/v1/auth/legacyLogin", headers=bearer)
        jar = getattr(entered, "cookies", None)
        cookies = jar.get_dict() if hasattr(jar, "get_dict") else dict(jar or {})
        if entered.status_code < 400 and cookies:  # the cookie is the user's own Panopto's, and goes nowhere else
            text = _download(reach, link, {}, cookies)
            ext, count = _captions(text)
    if not ext:
        raise NothingThere(CAPTIONS_REFUSED.format(name=one["name"]))
    return dict(one, text=text, ext=ext, words=count)


# ---------------------------------------------------------------- a practice run


class _Made:
    def __init__(self, body=None, text: str = "", code: int = 200):
        self.status_code, self.headers, self._body, self.text, self.cookies = code, {}, body, text, {}

    def json(self):
        if self._body is None:
            raise ValueError("not JSON")
        return self._body


def practice(now: datetime):
    """A made-up Panopto for a practice run: it answers like the real one and nothing is fetched."""
    from . import terms

    folder = "00000000-0000-4000-9000-000000000001"
    term = terms.practice_names(now)[0]

    def lecture(n: int, name: str, days: float, minutes: int, captions: bool = True, kept: str = folder, where: str = "A made-up course") -> dict:
        ident = f"00000000-0000-4000-8000-{n:012d}"
        return {"Id": ident, "Name": name, "Duration": minutes * 60, "StartTime": moment(now - timedelta(days=days)), "FolderDetails": {"Id": kept, "Name": where},
                "Urls": {"CaptionDownloadUrl": f"/Panopto/Pages/Transcription/GenerateSRT.ashx?id={ident}" if captions else None}}

    lectures = [lecture(1, "Lecture 9: Water supply networks", 2, 50), lecture(2, "Lecture 8: Pumps and head loss", 4, 48), lecture(3, "Guest talk: Site visit briefing", 9, 35, captions=False)]
    # The folders of the made-up school's courses: one course's own, two that could be another's, and none for the rest.
    bio, math, more = (f"00000000-0000-4000-9000-00000000000{n}" for n in (2, 3, 4))
    names = {folder: "A made-up course", bio: f"BIO 201 {term}", math: f"MATH 240 {term}: Section videos", more: f"MATH 240 {term}: Class recordings"}
    topics = ["Membrane transport II", "Membrane transport I", "Osmosis and water potential", "The cell membrane", "Enzymes II", "Enzymes I", "Proteins", "Water and life"]
    held = {folder: lectures, bio: [lecture(20 - at, f"Lecture {20 - at}: {topic}", 0.1 + at * 2, 48 + at % 4, captions=at > 0, kept=bio, where=names[bio]) for at, topic in enumerate(topics)],
            math: [lecture(41, "Section 6: Integration by parts", 3, 50, kept=math, where=names[math])], more: [lecture(51, "Class 14: Areas between curves", 2, 80, kept=more, where=names[more])]}
    said = ["Good morning, everyone. This is a made-up lecture for a practice run.", "A supply network carries water from a source to the people who use it.",
            "Pressure falls along a pipe: that fall is called head loss.", "A tank on high ground stores water and keeps the pressure steady.",
            "Problem set 9 is due on Friday at five.", "Next week we look at pumps."]
    captions = "\n".join(f"{at + 1}\n00:00:{at * 5:02d},000 --> 00:00:{at * 5 + 4:02d},000\n{line}\n" for at, line in enumerate(said))

    def door(method, url, headers=None, params=None, data=None, cookies=None):
        path = urlsplit(url).path
        if path.endswith("/oauth2/connect/token"):
            return _Made({"access_token": "practice", "expires_in": 3600, "refresh_token": "practice"})
        if path.endswith("/users/me/sessions/viewed"):
            return _Made({"Results": lectures})
        if path.endswith("/folders/search"):
            asked = str((params or {}).get("searchQuery") or "").casefold()
            return _Made({"Results": [{"Id": ident, "Name": name} for ident, name in names.items() if asked and asked in name.casefold()]})
        if "/folders/" in path and path.endswith("/sessions"):
            return _Made({"Results": held.get(path.split("/")[-2], []) if not (params or {}).get("pageNumber") else []})
        if "/api/v1/sessions/" in path:
            one = next((each for rows in held.values() for each in rows if each["Id"] == path.rsplit("/", 1)[-1]), None)
            return _Made(one) if one else _Made({}, code=404)
        if path.endswith("GenerateSRT.ashx"):
            return _Made(None, captions)
        return _Made({}, code=404)

    return door


DECLARATION = Connection(
    key=KEY, name="Panopto", about=ABOUT, leaves=LEAVES, practice=practice, begin=begin, finish=finish, puts_right=PUTS_RIGHT, listed=listed, fetch=fetch, groups=groups, within=within,
    search=search, site=A_SITE, not_site=NOT_A_SCHOOL,
    gives=Gives(what="Captions", listed="Lectures you've watched, newest first", paste="Or paste a lecture's link",
                placeholder="https://yourschool.hosted.panopto.com/Panopto/Pages/Viewer.aspx?id=…", grouped="Panopto folder",
                follows="The captions of every lecture in the folders you choose, and of new ones as they are recorded: looked for when Noir opens and every few hours "
                        "while it is open. They are kept on this computer, in Noir's own folder. Nothing in Panopto is changed.",
                finds="Noir finds each course's folder by the course's name, and reads the captions of this term's lectures as they come, and of the next term's courses when they begin. "
                      "Never the video. Each course's lectures go into its Space, where the agent that reads documents there may read them.",
                find="Find my courses' lectures"),
    ways=(
        Way(CLIENT, "API client", "You make an API client in Panopto, then sign in there.", title="Read my lectures from Panopto",
            reads="Your courses' own folders: their lectures' names, days and captions, looked for when Noir opens and about every three hours while it is open. "
                  "The list of lectures you've watched, when you ask for it. Never the video.",
            due=False, signs_in=True, holds=("refresh",),
            settings=(Setting("address", "Your school's Panopto", ADDRESS, where="What the address bar shows while a lecture is open.", placeholder="yourschool.hosted.panopto.com"),
                      Setting("client", "Client ID", TEXT, where="Panopto shows it once the API client is made.",
                              before="In Panopto: your name at the top right, User Settings, API Clients, Create new API Client. Give it any name, and these values. With another Client type the sign-in won't work.",
                              copy=(("Client type", "Server-side Web Application"), ("Redirect URL", f"http://localhost:{PORT}{PATH}"), ("CORS Origin URL", CORS))),
                      Setting("secret", "Client Secret", SECRET, where="Shown beside the Client ID. Kept in this computer's password store, never in a file.")),
            note=("Your browser opens your school's own sign-in. Noir never sees your password. If Panopto won't let you make an API client, your school keeps "
                  "that for its administrators: download a lecture's captions in Panopto and add the file instead.")),
    ),
)
