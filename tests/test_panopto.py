"""Panopto: a lecture's captions, handed to a task when the user picks the lecture. The
sign-in is Panopto's own, in the user's browser: nothing is kept until the browser has come
back and Panopto took what it brought, the secrets go to the password store and nowhere
else, and the pass goes nowhere but the address the user gave. Panopto is played by a
stand-in and the browser by a plain request to this computer: no test reaches the internet,
none opens a browser, and none touches the computer's real password store."""

import html
import json
import socket
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

import pytest
import requests

from concierge import connections
from concierge.agents.files import captions_text
from concierge.connections import (CAME_BACK, CAME_BACK_BADLY, CATALOG, DECLINED, FETCHED, NO_STORE, NOBODY_CAME, NOT_CONNECTED, NOT_KEPT, NOT_KNOWN, NOT_THIS_ONE,
                                   NOT_BY_THIS_WAY, NOT_UNDERSTOOD, NOTHING_TO_GIVE, PORT_BUSY, SECRET_GONE, Connections, MemoryKeys, Wait, panopto)
from concierge.connections.shape import ADDRESS, SECRET, TEXT, ConnectionProblem, Reach, SignedOut
from concierge.ui.workspace import Bridge
from concierge.ui.workspace.saved import SavedWorkspace

NOW = datetime(2026, 12, 20, 9, 30, tzinfo=timezone.utc)
BASE = "https://school.panopto.test"
CLIENT_ID = "made-up-client-0042"
CLIENT_SECRET = "made-up-secret-9917"
CODE = "made-up-code-5521"
COOKIE = "made-up-cookie-3308"
L9, L8, GUEST, GONE, SHUT = (f"{n}{n}{n}{n}{n}{n}{n}{n}-{n}{n}{n}{n}-4{n}{n}{n}-8{n}{n}{n}-{n}{n}{n}{n}{n}{n}{n}{n}{n}{n}{n}{n}" for n in "12345")
TYPED = {"address": " school.panopto.test/Panopto/Pages/Home.aspx ", "client": f" {CLIENT_ID} ", "secret": f" {CLIENT_SECRET} "}

SAID = ["Good morning. Today is about supply networks.", "Head loss is the pressure lost along a pipe.", "Head loss is the pressure lost along a pipe.",
        "Zone B's tank sits at 164 metres.", "Problem set 9 is due on Friday at 17:00."]
SRT = "\ufeff" + "\r\n".join(f"{at + 1}\r\n00:00:{at * 4:02d},000 --> 00:00:{at * 4 + 3:02d},500\r\n{line}\r\n" for at, line in enumerate(SAID))
LOGIN_PAGE = "<!DOCTYPE html><html><head><title>Sign in</title></head><body>Sign in to Panopto</body></html>"


class Reply:
    def __init__(self, body=None, code=200, headers=None, text=None, cookies=None):
        self.status_code, self.headers, self._body, self.cookies = code, headers or {}, body, cookies or {}
        self.text = text if text is not None else json.dumps(body)

    def json(self):
        if self._body is None:
            raise ValueError("not JSON")
        return self._body


def lecture(ident, name, minutes, days_ago, captions="/Panopto/Pages/Transcription/GenerateSRT.ashx?id={id}&language=English_USA", base=BASE):
    link = captions.format(id=ident) if captions else None
    return {"Id": ident.upper(), "Name": name, "Duration": minutes * 60 + 20, "StartTime": (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "FolderDetails": {"Id": "f-1", "Name": "CIVE 310"}, "Urls": {"ViewerUrl": f"{base}/Panopto/Pages/Viewer.aspx?id={ident}",
            "CaptionDownloadUrl": (link if link.startswith("http") else base + link) if link else None}}


class Panopto:
    """A made-up Panopto. It gives a pass for the right code or the right renewing pass, with the
    client's own ID and secret; each renewing pass works once; and it answers its lists only
    to a pass it gave that has not run out."""

    def __init__(self, base=BASE, cookie_only=False, captions=SRT):
        self.base, self.asked, self.cookie_only, self.captions = base, [], cookie_only, captions
        self.passes, self.renewing, self.good, self.instead, self.codes = 0, None, set(), None, {CODE}
        self.lectures = {L9: lecture(L9, "Lecture 9:  Water supply   networks", 50, 2, base=base), L8: lecture(L8, "Lecture 8: Pumps / head loss?", 48, 4, base=base),
                         GUEST: lecture(GUEST, "Guest talk: Site visit briefing", 35, 9, captions=None, base=base)}

    def calls(self, part):
        return [one for one in self.asked if part in one["url"]]

    def __call__(self, method, url, headers=None, params=None, data=None, cookies=None):
        asked = {"method": method, "url": url, "headers": dict(headers or {}), "params": dict(params or {}), "data": dict(data or {}), "cookies": dict(cookies or {})}
        self.asked.append(asked)
        if self.instead is not None:
            answer = self.instead(asked) if callable(self.instead) else self.instead
            if answer is not None:
                return answer
        there = urlsplit(url)
        if f"{there.scheme}://{there.netloc}" != self.base:
            return Reply({"stolen": True}, text="another site answered")
        bearer = asked["headers"].get("Authorization", "")[7:] if asked["headers"].get("Authorization", "").startswith("Bearer ") else ""
        if there.path == "/Panopto/oauth2/connect/token":
            told = asked["data"]
            if method != "POST" or told.get("client_id") != CLIENT_ID or told.get("client_secret") != CLIENT_SECRET:
                return Reply({"error": "invalid_client"}, 400)
            fine = (told.get("grant_type") == "authorization_code" and told.get("code") in self.codes and told.get("redirect_uri") == panopto.redirect()) or \
                   (told.get("grant_type") == "refresh_token" and told.get("refresh_token") and told.get("refresh_token") == self.renewing)
            if not fine:
                return Reply({"error": "invalid_grant"}, 400)
            self.codes.discard(told.get("code"))
            self.passes += 1
            self.renewing = f"made-up-renewing-{self.passes}"
            self.good.add(f"made-up-pass-{self.passes}")
            return Reply({"access_token": f"made-up-pass-{self.passes}", "expires_in": 3600, "token_type": "Bearer", "refresh_token": self.renewing})
        if there.path == "/Panopto/Pages/Transcription/GenerateSRT.ashx":
            entered = asked["cookies"].get(".ASPXAUTH") == COOKIE or (bearer in self.good and not self.cookie_only)
            return Reply(None, text=self.captions) if entered else Reply(None, text=LOGIN_PAGE)
        if bearer not in self.good:
            return Reply({"Error": {"Message": "Unauthorized"}}, 401)
        if there.path == "/Panopto/api/v1/auth/legacyLogin":
            return Reply({}, cookies={".ASPXAUTH": COOKIE})
        if there.path == "/Panopto/api/v1/users/me/sessions/viewed":
            return Reply({"Results": [self.lectures[L9], "not a row", {"Id": "not-an-id", "Name": "No lecture"}, self.lectures[L8], self.lectures[GUEST]]})
        if there.path.startswith("/Panopto/api/v1/sessions/"):
            ident = there.path.rsplit("/", 1)[-1]
            if ident == SHUT:
                return Reply({}, 403)
            return Reply(self.lectures[ident]) if ident in self.lectures else Reply({}, 404)
        return Reply({}, 404)


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def browser(address, timeout=5):
    """What the user's browser does when a sign-in sends it back: one plain request to this
    computer. Hands back the page as a person would read it."""
    try:
        with urllib.request.urlopen(address, timeout=timeout) as reply:
            return reply.status, html.unescape(reply.read().decode("utf-8"))
    except urllib.error.HTTPError as refused:
        return refused.code, html.unescape(refused.read().decode("utf-8", errors="replace"))


def listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def until(test, seconds=3.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.02)
    return bool(test())


@pytest.fixture
def port(monkeypatch):
    """The sign-in comes back to a port of this test's own, never the real one."""
    free = free_port()
    monkeypatch.setattr(panopto, "PORT", free)
    return free


class Home:
    """One made-up user's Noir: its connections, its password store, its Panopto and what the window was told."""

    def __init__(self, tmp_path, door=None, keys=None, now=NOW):
        self.path, self.keys, self.door, self.told, self.now = tmp_path / "connections.json", keys or MemoryKeys(), door or Panopto(), [], now
        self.places = Connections(path=self.path, keys=self.keys, get=self.door, now=lambda: self.now)
        self.places.hear(self.told.append)

    def state(self):
        return next(one for one in self.places.listing()["connections"] if one["key"] == "panopto")["state"]

    def begin(self, typed=TYPED):
        done = self.places.connect("panopto", "client", dict(typed))
        assert done["ok"] is True and done["waiting"] is True, done
        return done["open"], parse_qs(urlsplit(done["open"]).query)["state"][0]

    def come_back(self, port, state, code=CODE, more=""):
        return browser(f"http://127.0.0.1:{port}/redirect?code={code}&state={state}{more}")

    def sign_in(self, port):
        _, state = self.begin()
        status, page = self.come_back(port, state)
        assert status == 200 and CAME_BACK.format(name="Panopto") in page, page
        assert until(lambda: not listening(port))  # the wait is over
        return self

    def file(self):
        return self.path.read_text(encoding="utf-8") if self.path.exists() else ""


@pytest.fixture
def home(tmp_path, port):
    made = Home(tmp_path)
    yield made
    made.places.stop()


@pytest.fixture
def signed(home, port):
    return home.sign_in(port)


SECRETS = (CLIENT_SECRET, CODE, COOKIE, "made-up-pass", "made-up-renewing")


def holds_a_secret(*told):
    text = json.dumps(told, default=str)
    return [secret for secret in SECRETS if secret in text]


# ---------------------------------------------------------------- the declaration


def test_panopto_is_declared_whole_and_says_what_to_make_and_that_no_password_is_seen():
    place = CATALOG["panopto"]
    (way,) = place.ways
    assert place.name == "Panopto" and way.key == "client" and way.signs_in and not way.due and not way.states and way.holds == ("refresh",)
    assert [(one.slot, one.kind) for one in way.settings] == [("address", ADDRESS), ("client", TEXT), ("secret", SECRET)]
    client = way.settings[1]
    assert "API Clients" in client.before and client.copy == (("Client type", "Server-side Web Application"), ("Redirect URL", "http://localhost:9127/redirect"),
                                                              ("CORS Origin URL", "https://localhost"))
    assert panopto.PORT == 9127 and panopto.redirect() == client.copy[1][1]  # what the user types into Panopto is what Noir says and listens at
    assert "never sees your password" in way.note and "administrators" in way.note and "add the file" in way.note
    assert "Never the video" in way.reads and "nothing there is changed" in place.leaves and "nowhere else" in place.leaves and "your courses' names" in place.leaves
    assert place.gives.what == "Captions" and place.gives.listed and place.gives.paste and place.listed and place.fetch and place.begin and place.finish
    assert not place.check and not place.read  # it has no dates: nothing of it is ever read on a timer


@pytest.mark.parametrize("typed, base", [
    ("school.hosted.panopto.com", "https://school.hosted.panopto.com"),
    (" https://School.Hosted.Panopto.com/Panopto/Pages/Viewer.aspx?id=abc ", "https://school.hosted.panopto.com"),
    ("http://127.0.0.1:5000/Panopto", "http://127.0.0.1:5000"),
])
def test_a_schools_address_is_its_host_and_nothing_after_it(typed, base):
    assert panopto.address_of(typed) == base


@pytest.mark.parametrize("typed, why", [
    ("", panopto.NOT_AN_ADDRESS), ("my school", panopto.NOT_AN_ADDRESS), ("panopto", panopto.NOT_AN_ADDRESS), ("ftp://school.panopto.test", panopto.NOT_AN_ADDRESS),
    ("https://me:secret@school.panopto.test", panopto.NOT_AN_ADDRESS), ("http://school.panopto.test", panopto.NOT_SECURE), ("http://localhost.test:9", panopto.NOT_SECURE),
])
def test_what_is_no_address_or_not_secure_is_refused_in_words(typed, why):
    with pytest.raises(ConnectionProblem) as said:
        panopto.address_of(typed)
    assert str(said.value) == why


def test_which_lecture_is_meant_is_read_from_an_id_or_a_link_and_a_link_for_another_site_is_refused():
    assert panopto.lecture_id(L9.upper(), BASE) == L9
    assert panopto.lecture_id(f" {BASE}/Panopto/Pages/Viewer.aspx?id={L9}&start=120 ", BASE) == L9
    assert panopto.lecture_id(f"school.panopto.test/Panopto/Pages/Embed.aspx?tid=x&id={L8.upper()}", BASE) == L8
    assert panopto.lecture_id(f"{BASE}/Panopto/Podcast/Stream/{L8}.mp4", BASE) == L8
    for not_one in ("", "lecture nine", f"{BASE}/Panopto/Pages/Home.aspx", f"{BASE}/Panopto/Pages/Viewer.aspx?id=12345", "nonsense"):
        with pytest.raises(ConnectionProblem) as said:
            panopto.lecture_id(not_one, BASE)
        assert str(said.value) == panopto.NOT_A_LECTURE
    with pytest.raises(ConnectionProblem) as said:
        panopto.lecture_id(f"https://elsewhere.test/Panopto/Pages/Viewer.aspx?id={L9}", BASE)
    assert str(said.value) == panopto.ANOTHER_SITE.format(there="elsewhere.test", host="school.panopto.test")


def test_the_sign_ins_address_is_at_the_users_own_panopto_and_never_holds_the_secret():
    begun = panopto.begin("client", TYPED, "made-up-state")
    assert begun["values"] == {"address": BASE, "client": CLIENT_ID, "secret": CLIENT_SECRET} and begun["port"] == panopto.PORT and begun["path"] == "/redirect"
    there = urlsplit(begun["open"])
    assert f"{there.scheme}://{there.netloc}{there.path}" == f"{BASE}/Panopto/oauth2/connect/authorize"
    assert parse_qs(there.query) == {"client_id": [CLIENT_ID], "response_type": ["code"], "redirect_uri": [panopto.redirect()], "scope": ["openid api offline_access"],
                                     "state": ["made-up-state"]}
    assert CLIENT_SECRET not in begun["open"]
    for typed, why in ((dict(TYPED, client=" "), panopto.NO_CLIENT), (dict(TYPED, client="two words"), panopto.NO_CLIENT), (dict(TYPED, secret=""), panopto.NO_SECRET),
                       (dict(TYPED, address="http://school.panopto.test"), panopto.NOT_SECURE)):
        with pytest.raises(ConnectionProblem) as said:
            panopto.begin("client", typed, "s")
        assert str(said.value) == why


# ---------------------------------------------------------------- signing in


def test_nothing_is_kept_until_the_browser_comes_back_and_then_the_secrets_are_in_the_password_store_only(home, port):
    address, state = home.begin()
    assert urlsplit(address).netloc == "school.panopto.test" and len(state) >= 40
    # Waiting: not connected, nothing in the password store, nothing in a file, Panopto not asked anything.
    waiting = home.state()
    assert waiting["connected"] is False and waiting["signing"] == {"way": "client", "waiting": True, "why": ""}
    assert home.keys.held == {} and not home.path.exists() and home.door.asked == [] and listening(port)
    status, page = home.come_back(port, state)
    assert status == 200 and CAME_BACK.format(name="Panopto") in page
    now = home.state()
    assert now == {"connected": True, "way": "client", "label": "API client", "reads": CATALOG["panopto"].way("client").reads, "states": False, "due": False, "signs_in": True,
                   "gives": True, "shown": {"address": "school.panopto.test", "client": CLIENT_ID}, "site": "school.panopto.test", "since": "2026-12-20T09:30:00Z", "checked": "", "found": "signed in",
                   "error": "", "count": 0, "pasted": False, "lists": [], "signing": None,
                   "window": False, "out": False, "stopped": False, "every": 0, "courses": [],
                   "finds": True, "finding": False, "find_error": "", "looked": []}  # the form said each course's own is found, and pressing it was the yes
    # The code was exchanged once, at the user's own Panopto, with the client's ID and secret in the request's body as Panopto's own example sends them.
    (exchange,) = home.door.asked
    assert exchange["method"] == "POST" and exchange["url"] == f"{BASE}/Panopto/oauth2/connect/token"
    assert exchange["data"] == {"grant_type": "authorization_code", "code": CODE, "redirect_uri": panopto.redirect(), "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET}
    # The secret and the renewing pass are in the password store and nowhere else; the hour's pass is in memory only.
    assert home.keys.held == {"panopto:secret": CLIENT_SECRET, "panopto:refresh": "made-up-renewing-1"}
    kept = json.loads(home.file())["connections"]["panopto"]
    assert kept == {"way": "client", "values": {"address": BASE, "client": CLIENT_ID}, "since": "2026-12-20T09:30:00Z", "found": "signed in", "checked": "", "error": "", "items": [], "finds": True}
    assert not holds_a_secret(home.file(), home.places.listing(), home.told, page)
    # The window is told when it has come back, with nobody asking.
    assert home.told and home.told[-1]["connections"][1]["state"]["connected"] is True
    assert until(lambda: not listening(port))


def test_only_the_answer_to_the_sign_in_being_waited_for_is_taken_and_only_once(home, port):
    _, state = home.begin()
    for wrong in ("", "guess", state[:-1], state + "x"):
        status, page = browser(f"http://127.0.0.1:{port}/redirect?code={CODE}&state={wrong}")
        assert status == 200 and NOT_THIS_ONE in page
    assert home.state()["signing"]["waiting"] is True and home.door.asked == [] and home.keys.held == {} and listening(port)
    assert home.come_back(port, state)[1].count(CAME_BACK.format(name="Panopto")) == 1
    assert home.state()["connected"] is True and len(home.door.calls("/connect/token")) == 1
    assert until(lambda: not listening(port))
    # A second sign-in is a new wait with a new state: the old answer is nothing to it.
    _, again = home.begin()
    assert again != state
    assert connections.OLD_TAB in home.come_back(port, state)[1] and len(home.door.calls("/connect/token")) == 1


def test_the_same_answer_arriving_twice_is_taken_once(home, port, monkeypatch):
    _, state = home.begin()
    taken = []
    real = panopto.DECLARATION.finish
    monkeypatch.setattr(connections.CATALOG["panopto"].__class__, "finish", property(lambda self: lambda *told: (taken.append(told[1]), real(*told))[1]), raising=False)
    signing = home.places._signing["panopto"]
    assert home.places._answered("panopto", {"state": state, "code": CODE}) == (CAME_BACK.format(name="Panopto"), True)
    assert home.places._answered("panopto", {"state": state, "code": CODE}) == (CAME_BACK.format(name="Panopto"), False)
    assert taken == [CODE] and signing["answered"] is True


def test_the_page_the_browser_is_shown_never_holds_what_it_brought_and_nothing_else_is_answered(home, port, capsys):
    _, state = home.begin()
    status, page = browser(f"http://127.0.0.1:{port}/redirect?code=%3Cscript%3Ealert(1)%3C/script%3E&state=%3Cb%3Ehello%3C/b%3E&error=%3Cimg%3E")
    assert status == 200 and "alert(1)" not in page and "hello" not in page and "<img>" not in page and connections.TURNED_BACK.format(name="Panopto") in page
    assert not any(brought in json.dumps(home.places.listing()) for brought in ("alert(1)", "hello", "<img>"))  # nor does the card
    for other in ("/", "/redirect/", "/redirect2", "/favicon.ico", "/Redirect"):
        status, page = browser(f"http://127.0.0.1:{port}{other}?code={CODE}&state={state}")
        assert status == 404 and CODE not in page and state not in page
    assert home.state()["signing"]["waiting"] is True and home.door.asked == []
    home.come_back(port, state)
    # Nothing of an arrival is printed or logged: the address asked for holds the code.
    printed = capsys.readouterr()
    assert printed.out == "" and printed.err == ""


def test_the_wait_listens_on_this_computer_only():
    port = free_port()
    wait = Wait(port, "/redirect", lambda query: ("ok", True), 30, lambda: None)
    wait.start()
    try:
        assert {server.server_address[0] for server in wait._servers} <= {"127.0.0.1", "::1"} and wait._servers[0].server_address == ("127.0.0.1", port)
        assert all(server.allow_reuse_address is False for server in wait._servers)
    finally:
        wait.close()
    wait.close()  # closing twice is nothing
    assert until(lambda: not listening(port))


@pytest.mark.parametrize("more, code, why", [("&error=access_denied", CODE, f"{DECLINED.format(name='Panopto')} {panopto.PUTS_RIGHT}"), ("", "", f"{DECLINED.format(name='Panopto')} {panopto.PUTS_RIGHT}"),
                                             ("", "a-code-panopto-never-gave", panopto.CODE_REFUSED)])
def test_a_sign_in_that_comes_to_nothing_keeps_nothing_and_says_why(home, port, more, code, why):
    _, state = home.begin()
    status, page = home.come_back(port, state, code=code, more=more)
    assert status == 200 and CAME_BACK_BADLY in page and why not in page  # the browser is sent back to Noir for the reason
    assert home.state()["connected"] is False and home.state()["signing"] == {"way": "client", "waiting": False, "why": why}
    assert home.keys.held == {} and not home.path.exists() and home.told[-1]["connections"][1]["state"]["signing"]["why"] == why
    assert until(lambda: not listening(port)) and not holds_a_secret(home.places.listing(), page)
    # Putting the reason away leaves nothing behind.
    assert home.places.stop_connecting("panopto")["connections"][1]["state"]["signing"] is None


def test_a_wrong_client_id_or_secret_is_said_without_the_secret(home, port):
    _, state = home.begin(dict(TYPED, secret="made-up-wrong-secret"))
    home.come_back(port, state)
    assert home.state()["signing"]["why"] == panopto.BAD_CLIENT and home.keys.held == {} and "made-up-wrong-secret" not in json.dumps(home.places.listing())


@pytest.mark.parametrize("answer, why", [
    (Reply({"error": "server_error"}, 500), panopto.TROUBLED.format(host="school.panopto.test")), (Reply({}, 429), panopto.BUSY),
    (Reply(None, 200, text="<html>not Panopto</html>"), panopto.NOT_PANOPTO.format(host="school.panopto.test")), (Reply({"token_type": "Bearer"}), panopto.NOT_PANOPTO.format(host="school.panopto.test")),
    (Reply({}, 302, headers={"Location": "https://login.elsewhere.test/x"}), panopto.MOVED.format(to="login.elsewhere.test")),
    (Reply({}, 404), panopto.NOT_PANOPTO.format(host="school.panopto.test")),
])
def test_what_panopto_answers_badly_at_the_exchange_is_said_and_nothing_is_kept(home, port, answer, why):
    home.door.instead = answer
    _, state = home.begin()
    home.come_back(port, state)
    assert home.state()["signing"] == {"way": "client", "waiting": False, "why": why} and home.keys.held == {} and not home.path.exists()


@pytest.mark.parametrize("trouble, why", [(requests.Timeout("slow"), panopto.TOO_SLOW), (requests.ConnectionError(f"no route, said with {CLIENT_SECRET}"), panopto.UNREACHED)])
def test_a_panopto_that_does_not_answer_is_said_by_its_host_alone(home, port, trouble, why):
    def instead(asked):
        raise trouble

    home.door.instead = instead
    _, state = home.begin()
    home.come_back(port, state)
    assert home.state()["signing"]["why"] == why.format(host="school.panopto.test") and not holds_a_secret(home.places.listing())


def test_a_fault_in_the_reading_is_said_without_the_faults_own_words(home, port):
    def instead(asked):
        raise RuntimeError(f"something broke while holding {CLIENT_SECRET}")

    home.door.instead = instead
    _, state = home.begin()
    home.come_back(port, state)
    assert home.state()["signing"]["why"] == NOT_UNDERSTOOD.format(name="Panopto") and not holds_a_secret(home.places.listing(), home.told)


def test_nobody_coming_back_ends_the_wait_and_keeps_nothing(home, port, monkeypatch):
    monkeypatch.setattr(connections, "SIGN_IN_SECONDS", 0.15)
    _, state = home.begin()
    assert until(lambda: home.state()["signing"]["waiting"] is False)
    assert home.state()["signing"]["why"].startswith(NOBODY_CAME.format(name="Panopto")) and home.keys.held == {} and not home.path.exists()
    assert until(lambda: not listening(port)) and home.told[-1]["connections"][1]["state"]["signing"]["waiting"] is False


def test_a_new_sign_in_begun_the_moment_one_ended_is_not_told_the_port_is_busy(home, port):
    # The wait lets go of its port a moment after it answered the browser: a sign-in begun in that moment waits for it.
    for more, ends in (("&error=access_denied", False), ("", True)):
        _, state = home.begin()
        home.come_back(port, state, more=more)
        assert home.state()["connected"] is ends
    home.door.codes.add(CODE)
    _, state = home.begin()  # at once, after one that worked
    assert home.state()["signing"]["waiting"] is True and listening(port)
    home.places.stop_connecting("panopto")
    _, state = home.begin()  # and at once after one given up on
    assert CAME_BACK.format(name="Panopto") in home.come_back(port, state)[1]
    assert len(home.places._waits) <= 2 and until(lambda: not listening(port))  # no wait is kept once it is over


def test_giving_up_closes_the_wait_and_a_late_answer_is_taken_by_nobody(home, port):
    _, state = home.begin()
    assert home.places.stop_connecting("panopto")["connections"][1]["state"]["signing"] is None
    assert until(lambda: not listening(port)) and home.keys.held == {} and home.door.asked == []
    assert home.places._answered("panopto", {"state": state, "code": CODE}) == (connections.OLD_TAB, False)
    assert home.state()["connected"] is False


# ---- what a sign-in that goes wrong says. The user's own first try (24 December 2026) ended on "This isn't the sign-in Noir
# is waiting for", with the card still waiting and no word of the cause: an API client made with another Client type.


CHECK = "Its Client type must be Server-side Web Application, and its Redirect URL http://localhost:9127/redirect."


def back(home):
    """What the card says of a browser that came back with something else, while Noir goes on waiting."""
    signing = home.state()["signing"]
    assert signing["waiting"] is True and signing["why"] == ""
    return signing.get("back", "")


def visit(port, query=""):
    status, page = browser(f"http://127.0.0.1:{port}/redirect{query}")
    assert status == 200
    return page


@pytest.mark.parametrize("query", ["?error=unauthorized_client", "?error=invalid_request&error_description=made-up-words", "?error=access_denied&state=", "?error=server_error&state=not-ours"])
def test_an_error_sent_back_with_no_mark_of_this_sign_in_says_on_the_card_what_to_check(home, port, query):
    _, state = home.begin()
    assert back(home) == ""
    page = visit(port, query)
    assert connections.TURNED_BACK.format(name="Panopto") in page and "made-up-words" not in page
    said = back(home)
    assert said.startswith("Panopto sent your browser back without signing you in.") and CHECK in said and said.endswith("To type anything again, press Stop waiting first.") and "made-up-words" not in said
    # The window is told with nobody asking, and once: the same thing again is no news.
    assert home.told[-1]["connections"][1]["state"]["signing"]["back"] == said
    told = len(home.told)
    visit(port, query)
    assert len(home.told) == told
    # Nothing was taken from it and the wait goes on: the real answer is still taken, and the note goes with the wait.
    assert listening(port) and home.door.asked == [] and home.keys.held == {}
    assert CAME_BACK.format(name="Panopto") in home.come_back(port, state)[1] and home.state()["signing"] is None


@pytest.mark.parametrize("query", ["", "?", f"?code={CODE}", f"?code={CODE}&state=guess", "?state=guess"])
def test_an_answer_noir_cannot_match_is_never_taken_and_the_card_says_what_to_do(home, port, query):
    home.begin()
    assert NOT_THIS_ONE in visit(port, query) and "Go back to Noir" in NOT_THIS_ONE
    said = back(home)
    assert said.startswith("Your browser came back without the sign-in Noir is waiting for.") and "Open the sign-in again" in said and CHECK in said
    assert home.door.asked == [] and home.keys.held == {} and not home.path.exists() and listening(port)


def test_signing_in_pressed_twice_is_one_sign_in_so_either_tab_works(home, port):
    address, state = home.begin()
    again, same = home.begin()
    assert (again, same) == (address, state) and listening(port)
    assert CAME_BACK.format(name="Panopto") in home.come_back(port, state)[1] and home.state()["connected"] is True


@pytest.mark.parametrize("change", [{"client": "made-up-client-0043"}, {"secret": "made-up-secret-9918"}, {"address": "other.panopto.test"}])
def test_with_anything_typed_differently_it_is_a_new_sign_in_and_the_old_tab_is_said_to_be_old(home, port, change):
    _, first = home.begin()
    _, second = home.begin(dict(TYPED, **change))
    assert second != first
    page = home.come_back(port, first)[1]
    assert connections.OLD_TAB in page and home.door.asked == [] and home.keys.held == {}
    assert back(home) == connections.BACK_OLD and "newest tab" in back(home)
    assert home.places._signing["panopto"]["state"] == second and listening(port)


def test_opening_the_sign_in_again_puts_the_note_away_and_gives_the_whole_time_again(home, port, monkeypatch):
    monkeypatch.setattr(connections, "SIGN_IN_SECONDS", 1.2)
    for again in (lambda: home.places.sign_in("panopto"), home.begin):
        home.begin()
        visit(port)
        assert back(home)
        time.sleep(0.7)
        again()
        assert back(home) == "" and next(one for one in home.told[-1]["connections"] if one["key"] == "panopto")["state"]["signing"].get("back")  # told when it came; what the press hands back has it gone
        time.sleep(0.7)  # past the first time, not past the second
        assert home.state()["signing"]["waiting"] is True and listening(port)
        assert until(lambda: home.state()["signing"]["waiting"] is False)
        assert until(lambda: not listening(port))
        home.places.stop_connecting("panopto")


def test_the_tab_that_worked_loaded_again_still_says_it_worked(home, port):
    _, state = home.begin()
    home.come_back(port, state)
    asked = len(home.door.asked)
    assert home.places._answered("panopto", {"state": state, "code": CODE}) == (CAME_BACK.format(name="Panopto"), False) and len(home.door.asked) == asked
    home.places.disconnect("panopto")  # and no longer once it is no longer so
    assert home.places._answered("panopto", {"state": state, "code": CODE}) == (connections.OLD_TAB, False)


def test_the_tab_that_failed_loaded_again_still_says_it_failed(home, port):
    _, state = home.begin()
    home.come_back(port, state, more="&error=access_denied")
    assert home.places._answered("panopto", {"state": state, "code": CODE}) == (CAME_BACK_BADLY, False)
    assert home.state()["signing"]["waiting"] is False and "back" not in home.state()["signing"] and home.state()["connected"] is False


def test_a_second_arrival_while_panopto_is_being_asked_is_told_to_wait_and_changes_nothing(home, port):
    _, state = home.begin()
    said = []

    def instead(asked):
        said.append(home.places._answered("panopto", {"state": state, "code": CODE}))
        home.places._answered("panopto", {"error": "server_error"})  # and something else entirely: no note to press anything while Panopto is asked
        said.append(home.state()["signing"])  # and Panopto then answers as it does

    home.door.instead = instead
    assert CAME_BACK.format(name="Panopto") in home.come_back(port, state)[1]
    assert said == [(connections.ALREADY_HAS, False), {"way": "client", "waiting": True, "why": ""}] and home.state()["connected"] is True


def test_every_way_a_sign_in_fails_says_what_to_check(home, port, monkeypatch):
    # Turned down with this sign-in's own mark.
    _, state = home.begin()
    home.come_back(port, state, more="&error=unauthorized_client")
    assert home.state()["signing"]["why"].startswith(DECLINED.format(name="Panopto")) and CHECK in home.state()["signing"]["why"]
    # The code refused, and the client refused: each says the type too, since that is what a wrong one can come to.
    for words in (panopto.CODE_REFUSED, panopto.BAD_CLIENT):
        assert "Client type is Server-side Web Application" in words
    # Nobody back at all, which is what an error shown on Panopto's own page looks like from here.
    monkeypatch.setattr(connections, "SIGN_IN_SECONDS", 0.15)
    home.begin()
    assert until(lambda: home.state()["signing"]["waiting"] is False)
    why = home.state()["signing"]["why"]
    assert why.startswith(NOBODY_CAME.format(name="Panopto")) and "If Panopto showed an error" in why and CHECK in why


def test_the_form_says_the_client_type_matters(home):
    way = CATALOG["panopto"].way("client")
    step = next(one for one in way.settings if one.before)
    assert ("Client type", "Server-side Web Application") in step.copy and "With another Client type the sign-in won't work." in step.before


def test_a_port_another_program_has_is_said_with_its_number_and_nothing_waits(home, port):
    with socket.socket() as other:
        other.bind(("127.0.0.1", port))
        other.listen(1)
        done = home.places.connect("panopto", "client", dict(TYPED))
    assert done == {"ok": False, "why": PORT_BUSY.format(name="Panopto", port=port)} and str(port) in done["why"]
    assert home.state()["signing"] is None and home.keys.held == {} and not home.path.exists()


def test_what_was_typed_is_looked_at_before_anything_is_opened(home, port):
    for typed, why in ((dict(TYPED, address="not an address"), panopto.NOT_AN_ADDRESS), (dict(TYPED, client="has a space"), panopto.NO_CLIENT),
                       (dict(TYPED, secret="  "), "Client Secret is needed."), (dict(TYPED, client=""), "Client ID is needed.")):
        assert home.places.connect("panopto", "client", typed) == {"ok": False, "why": why}
    assert home.places.connect("panopto", "token", dict(TYPED)) == {"ok": False, "why": NOT_KNOWN}
    assert home.state()["signing"] is None and not listening(port) and home.door.asked == []


def test_a_password_store_that_refuses_means_nothing_is_kept(tmp_path, port):
    class Refusing(MemoryKeys):
        def set(self, name, value):
            raise RuntimeError("no store")

    home = Home(tmp_path, keys=Refusing())
    _, state = home.begin()
    status, page = home.come_back(port, state)
    assert CAME_BACK_BADLY in page and home.state()["connected"] is False and home.state()["signing"] == {"way": "client", "waiting": False, "why": NO_STORE}
    assert not home.path.exists() and home.keys.held == {}


def test_signing_in_again_changes_nothing_until_it_has_worked(signed, port):
    home = signed
    before, kept = home.state(), dict(home.keys.held)
    # A new sign-in with a wrong secret: waited for, then refused. What was connected is as it was.
    _, state = home.begin(dict(TYPED, secret="made-up-wrong-secret"))
    during = home.state()
    assert during["connected"] is True and during["signing"]["waiting"] is True and home.keys.held == kept
    home.come_back(port, state)
    after = home.state()
    assert after["signing"] == {"way": "client", "waiting": False, "why": panopto.BAD_CLIENT} and home.keys.held == kept
    assert {name: value for name, value in after.items() if name != "signing"} == {name: value for name, value in before.items() if name != "signing"}
    assert home.places.material("panopto")["ok"] is True  # and it still works


def test_the_sign_in_can_be_opened_again_with_what_is_kept_and_nothing_typed(signed, port):
    home = signed
    home.door.codes.add("made-up-code-second")
    assert home.places.sign_in("canvas") == {"ok": False, "why": NOT_CONNECTED.format(name="Canvas")} and home.places.sign_in("nowhere") == {"ok": False, "why": NOT_KNOWN}
    done = home.places.sign_in("panopto")
    assert done["ok"] is True and done["waiting"] is True and CLIENT_SECRET not in done["open"] and parse_qs(urlsplit(done["open"]).query)["client_id"] == [CLIENT_ID]
    # Asked again while it waits, it is the same sign-in: one wait, one address.
    assert home.places.sign_in("panopto")["open"] == done["open"]
    state = parse_qs(urlsplit(done["open"]).query)["state"][0]
    assert CAME_BACK.format(name="Panopto") in home.come_back(port, state, code="made-up-code-second")[1]
    assert home.keys.held == {"panopto:secret": CLIENT_SECRET, "panopto:refresh": "made-up-renewing-2"} and home.state()["connected"] is True
    # With the secret gone from the password store there is nothing to sign in with: said, and nothing opens.
    assert until(lambda: not listening(port))
    home.keys.forget("panopto:secret")
    assert home.places.sign_in("panopto") == {"ok": False, "why": SECRET_GONE.format(name="Panopto")} and not listening(port)


def test_disconnecting_forgets_every_secret_and_ends_a_wait_and_leaves_what_was_fetched(signed, port):
    home = signed
    fetched = home.places.fetch("panopto", L9)
    home.begin()
    told = home.places.disconnect("panopto")
    state = told["connections"][1]["state"]
    assert state["connected"] is False and state["signing"] is None and state["gives"] is False and home.keys.held == {}
    assert "panopto" not in json.loads(home.file())["connections"] and until(lambda: not listening(port)) and home.places._held == {}
    assert home.places.material("panopto") == {"ok": False, "why": NOT_CONNECTED.format(name="Panopto")}
    assert (home.path.parent / FETCHED / "panopto").is_dir() and len(fetched["path"]) and open(fetched["path"], encoding="utf-8").read().count("-->") == len(SAID)


# ---------------------------------------------------------------- the lectures watched


def test_the_lectures_watched_are_listed_as_panopto_gave_them_newest_first(signed):
    home = signed
    told = home.places.material("panopto")
    assert told == {"ok": True, "items": [
        {"id": L9, "name": "Lecture 9: Water supply networks", "when": "2026-12-18T09:30:00Z", "minutes": 50, "folder": "CIVE 310"},
        {"id": L8, "name": "Lecture 8: Pumps / head loss?", "when": "2026-12-16T09:30:00Z", "minutes": 48, "folder": "CIVE 310"},
        {"id": GUEST, "name": "Guest talk: Site visit briefing", "when": "2026-12-11T09:30:00Z", "minutes": 35, "folder": "CIVE 310"}]}
    (asked,) = home.door.calls("/sessions/viewed")
    assert asked["method"] == "GET" and asked["url"] == f"{BASE}/Panopto/api/v1/users/me/sessions/viewed" and asked["headers"]["Authorization"] == "Bearer made-up-pass-1"
    assert asked["params"] == {"sortField": "CreatedDate", "sortOrder": "Desc", "pageNumber": 0, "includeCompleted": "true"}
    assert not holds_a_secret(told)


def test_no_more_lectures_are_listed_than_fit_to_pick_from(signed):
    home = signed
    home.door.instead = lambda asked: Reply({"Results": [lecture(f"{n:08d}-1111-4111-8111-111111111111", f"Lecture {n}", 50, n) for n in range(40)]}) if "/viewed" in asked["url"] else None
    assert len(home.places.material("panopto")["items"]) == panopto.LISTED == 12


def test_the_hours_pass_is_held_in_memory_and_renewed_only_when_it_has_run_out(signed):
    home = signed
    for _ in range(3):
        assert home.places.material("panopto")["ok"] is True
    assert len(home.door.calls("/connect/token")) == 1  # the one from the sign-in
    home.now = NOW + timedelta(minutes=58)  # two minutes left: still the same pass
    assert home.places.material("panopto")["ok"] is True and len(home.door.calls("/connect/token")) == 1
    home.now = NOW + timedelta(minutes=59, seconds=30)  # within a minute of running out: renewed before it is used
    assert home.places.material("panopto")["ok"] is True
    (first, renewal) = home.door.calls("/connect/token")
    assert renewal["data"] == {"grant_type": "refresh_token", "refresh_token": "made-up-renewing-1", "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET}
    assert home.door.calls("/sessions/viewed")[-1]["headers"]["Authorization"] == "Bearer made-up-pass-2"
    # Panopto gave a new renewing pass and takes the old one no more: the new one is in the password store at once.
    assert home.keys.held["panopto:refresh"] == "made-up-renewing-2" and not holds_a_secret(home.file())


def test_a_window_opened_again_is_still_connected_and_renews_its_pass_from_the_password_store(signed, tmp_path):
    home = signed
    again = Connections(path=home.path, keys=home.keys, get=home.door, now=lambda: NOW + timedelta(days=3))
    state = again.listing()["connections"][1]["state"]
    assert state["connected"] is True and state["signing"] is None and again._held == {}
    assert again.material("panopto")["ok"] is True
    assert home.door.calls("/connect/token")[-1]["data"]["refresh_token"] == "made-up-renewing-1" and home.keys.held["panopto:refresh"] == "made-up-renewing-2"


def test_a_pass_panopto_no_longer_takes_is_renewed_once_and_the_question_asked_again(signed):
    home = signed
    home.door.good.clear()  # Panopto forgot the pass before its hour was up
    assert home.places.material("panopto")["ok"] is True
    assert [one["headers"]["Authorization"] for one in home.door.calls("/sessions/viewed")] == ["Bearer made-up-pass-1", "Bearer made-up-pass-2"]
    assert len(home.door.calls("/connect/token")) == 2 and home.state()["error"] == ""


def test_a_sign_in_that_ran_out_is_said_on_the_card_until_it_works_again(signed, port):
    home = signed
    home.door.good.clear()
    home.door.renewing = "something else"  # the renewing pass is no longer taken either
    told = len(home.told)
    assert home.places.material("panopto") == {"ok": False, "why": panopto.SIGN_IN_AGAIN}
    assert home.state()["error"] == panopto.SIGN_IN_AGAIN and home.state()["connected"] is True
    assert len(home.told) == told + 1 and home.told[-1]["connections"][1]["state"]["error"] == panopto.SIGN_IN_AGAIN
    assert json.loads(home.file())["connections"]["panopto"]["error"] == panopto.SIGN_IN_AGAIN
    assert home.places.fetch("panopto", L9) == {"ok": False, "why": panopto.SIGN_IN_AGAIN} and len(home.told) == told + 1  # said once
    # Signed in again from the card, with nothing typed: the card is clear and it answers.
    home.door.codes.add("made-up-code-second")
    done = home.places.sign_in("panopto")
    home.come_back(port, parse_qs(urlsplit(done["open"]).query)["state"][0], code="made-up-code-second")
    assert home.state()["error"] == "" and home.places.material("panopto")["ok"] is True


def test_a_place_that_answers_again_is_no_longer_marked(signed):
    home = signed
    home.door.good.clear()
    kept, home.door.renewing = home.door.renewing, "something else"
    assert home.places.material("panopto")["ok"] is False and home.state()["error"] == panopto.SIGN_IN_AGAIN
    home.door.renewing = kept  # Panopto takes the renewing pass again: the trouble was its own, for a moment
    told = len(home.told)
    assert home.places.material("panopto")["ok"] is True and home.state()["error"] == "" and len(home.told) == told + 1
    assert json.loads(home.file())["connections"]["panopto"]["error"] == ""


def test_a_renewing_pass_gone_from_the_password_store_means_sign_in_again(signed):
    home = signed
    home.keys.forget("panopto:refresh")
    home.places._held.clear()
    assert home.places.material("panopto") == {"ok": False, "why": panopto.SIGN_IN_AGAIN} and home.state()["error"] == panopto.SIGN_IN_AGAIN
    home.keys.forget("panopto:secret")
    assert home.places.material("panopto") == {"ok": False, "why": SECRET_GONE.format(name="Panopto")}


def test_a_trouble_that_is_one_questions_own_is_not_put_on_the_card(signed):
    home = signed
    told = len(home.told)
    home.door.instead = lambda asked: Reply({}, 403) if "/viewed" in asked["url"] else None
    assert home.places.material("panopto") == {"ok": False, "why": panopto.NOT_LISTED}
    home.door.instead = lambda asked: Reply({}, 404) if "/viewed" in asked["url"] else None
    assert home.places.material("panopto") == {"ok": False, "why": panopto.NOT_LISTED}
    home.door.instead = lambda asked: Reply({"Results": "none"}) if "/viewed" in asked["url"] else None
    assert home.places.material("panopto") == {"ok": False, "why": panopto.NOT_PANOPTO.format(host="school.panopto.test")}
    home.door.instead = lambda asked: Reply({}, 503) if "/viewed" in asked["url"] else None
    assert home.places.material("panopto") == {"ok": False, "why": panopto.TROUBLED.format(host="school.panopto.test")}
    assert home.state()["error"] == "" and len(home.told) == told


def test_a_place_that_hands_tasks_nothing_or_is_not_connected_says_so(home):
    assert home.places.material("panopto") == {"ok": False, "why": NOT_CONNECTED.format(name="Panopto")}
    assert home.places.fetch("panopto", L9) == {"ok": False, "why": NOT_CONNECTED.format(name="Panopto")}
    assert home.places.material("nowhere") == {"ok": False, "why": NOT_KNOWN} and home.places.fetch("", L9) == {"ok": False, "why": NOT_KNOWN}
    # Canvas by its calendar link hands a task nothing; a place whose declaration gives nothing is said so too.
    home.places._state["canvas"] = {"way": "feed", "values": {"link": "https://canvas.school.test/feeds/calendars/x.ics"}, "since": "", "items": []}
    assert home.places.material("canvas") == {"ok": False, "why": NOT_BY_THIS_WAY.format(name="Canvas", way="calendar link")}
    assert home.places.fetch("canvas", "1/assignments/2") == {"ok": False, "why": NOT_BY_THIS_WAY.format(name="Canvas", way="calendar link")}
    from dataclasses import replace

    from concierge.connections import canvas as canvas_module

    home.places._state["canvas"]["way"] = "token"
    with pytest.MonkeyPatch.context() as patched:
        patched.setitem(CATALOG, "canvas", replace(canvas_module.DECLARATION, gives=None))
        assert home.places.material("canvas") == {"ok": False, "why": NOTHING_TO_GIVE.format(name="Canvas")}
    assert home.door.asked == []


def test_panopto_is_never_read_on_a_timer_and_is_no_source_of_what_is_due(signed):
    home = signed
    asked = len(home.door.asked)
    told = home.places.check()
    assert home.places.check("panopto") == told and len(home.door.asked) == asked
    assert told["due"] == {"items": [], "undated": [], "rest": [], "terms": [], "standing": [], "parts": [], "sources": [], "repeats": [], "hidden": []} and home.state()["checked"] == "" and home.state()["error"] == ""


# ---------------------------------------------------------------- one lecture's captions


def test_a_picked_lectures_captions_are_fetched_and_kept_as_a_file_in_noirs_own_folder(signed):
    home = signed
    got = home.places.fetch("panopto", L9)
    path = home.path.parent / FETCHED / "panopto" / "Lecture 9 Water supply networks.srt"
    assert got == {"ok": True, "name": "Lecture 9: Water supply networks", "words": 32, "minutes": 50, "what": "Captions", "from": "Panopto",
                   "kind": "file", "path": str(path)}
    # The file is the captions as Panopto keeps them, times and all; what a task reads of it is the words, a line said twice in a row once.
    assert path.read_text(encoding="utf-8") == SRT.lstrip("\ufeff").replace("\r\n", "\n") or path.read_bytes() == SRT.lstrip("\ufeff").encode("utf-8")
    assert captions_text(path.read_text(encoding="utf-8")).split("\n") == [SAID[0], SAID[1], SAID[3], SAID[4]] and got["words"] == sum(len(SAID[at].split()) for at in (0, 1, 3, 4))
    record, download = home.door.asked[-2:]
    assert record["url"] == f"{BASE}/Panopto/api/v1/sessions/{L9}" and record["method"] == "GET" and record["headers"]["Authorization"] == "Bearer made-up-pass-1"
    assert download["url"] == f"{BASE}/Panopto/Pages/Transcription/GenerateSRT.ashx?id={L9}&language=English_USA" and download["headers"] == {"Authorization": "Bearer made-up-pass-1"}
    assert all(one["method"] == "GET" for one in home.door.asked[1:]) and not home.door.calls("legacyLogin")  # every request reads; the cookie is asked for only when needed
    assert not holds_a_secret(got, home.file()) and sorted(one.name for one in path.parent.iterdir()) == [path.name]


def test_a_pasted_link_is_read_for_the_lectures_id_and_is_never_itself_fetched(signed):
    home = signed
    link = f"{BASE}/Panopto/Pages/Viewer.aspx?id={L8.upper()}&start=300"
    got = home.places.fetch("panopto", f"  {link} ")
    assert got["ok"] is True and got["name"] == "Lecture 8: Pumps / head loss?" and got["path"].endswith("Lecture 8 Pumps head loss.srt") and got["minutes"] == 48
    assert not home.door.calls("Viewer.aspx") and home.door.calls(f"/api/v1/sessions/{L8}")
    asked = len(home.door.asked)
    assert home.places.fetch("panopto", f"https://elsewhere.test/Panopto/Pages/Viewer.aspx?id={L8}") == {"ok": False, "why": panopto.ANOTHER_SITE.format(there="elsewhere.test", host="school.panopto.test")}
    assert home.places.fetch("panopto", "the lecture from Thursday") == {"ok": False, "why": panopto.NOT_A_LECTURE} and len(home.door.asked) == asked


def test_where_panopto_wants_its_cookie_for_a_download_it_is_asked_for_and_used_without_the_pass(signed):
    home = signed
    home.door.cookie_only = True
    got = home.places.fetch("panopto", L9)
    assert got["ok"] is True and got["words"] == 32
    first, entered, second = home.door.asked[-3:]
    assert "GenerateSRT.ashx" in first["url"] and first["headers"] == {"Authorization": "Bearer made-up-pass-1"} and first["cookies"] == {}
    assert entered["url"] == f"{BASE}/Panopto/api/v1/auth/legacyLogin" and entered["method"] == "GET" and entered["headers"] == {"Authorization": "Bearer made-up-pass-1"}
    assert second["url"] == first["url"] and second["cookies"] == {".ASPXAUTH": COOKIE} and second["headers"] == {}
    assert not holds_a_secret(got, home.file(), home.places.listing())


def test_captions_panopto_will_not_hand_over_are_said_with_the_way_that_still_works(signed):
    home = signed
    home.door.cookie_only = True
    home.door.instead = lambda asked: Reply({}, 401) if "legacyLogin" in asked["url"] else None
    told = home.places.fetch("panopto", L9)
    assert told == {"ok": False, "why": panopto.CAPTIONS_REFUSED.format(name="Lecture 9: Water supply networks")} and "Captions tab" in told["why"] and "add the file" in told["why"]
    assert not (home.path.parent / FETCHED).exists() and home.state()["error"] == ""


@pytest.mark.parametrize("captions", ["", "   \n ", LOGIN_PAGE, "<html><body>nothing</body></html>", '{"Error": "no"}', "1\n00:00:01,000 --> 00:00:02,000\n\n"])
def test_a_download_that_is_no_captions_is_refused_and_nothing_is_kept(signed, captions):
    home = signed
    home.door.captions = captions
    assert home.places.fetch("panopto", L9) == {"ok": False, "why": panopto.CAPTIONS_REFUSED.format(name="Lecture 9: Water supply networks")}
    assert not (home.path.parent / FETCHED).exists()


@pytest.mark.parametrize("captions, ext, words", [("WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHead loss is pressure lost.\n", ".vtt", 5),
                                                  ("Head loss is the pressure lost along a pipe.\nZone B's tank sits at 164 metres.\n", ".txt", 16)])
def test_captions_are_kept_as_the_kind_they_are(signed, captions, ext, words):
    home = signed
    home.door.captions = captions
    got = home.places.fetch("panopto", L9)
    assert got["ok"] is True and got["path"].endswith(f"Lecture 9 Water supply networks{ext}") and got["words"] == words


def test_a_lecture_with_no_captions_is_said_by_its_name_and_nothing_is_downloaded(signed):
    home = signed
    assert home.places.fetch("panopto", GUEST) == {"ok": False, "why": "“Guest talk: Site visit briefing” has no captions in Panopto, so there are no words to read."}
    assert not home.door.calls("GenerateSRT") and not home.door.calls("legacyLogin")


def test_a_lecture_that_is_not_there_or_not_this_accounts_is_said(signed):
    home = signed
    assert home.places.fetch("panopto", GONE) == {"ok": False, "why": panopto.NOT_FOUND}
    assert home.places.fetch("panopto", SHUT) == {"ok": False, "why": panopto.NOT_ALLOWED} and "add the file" in panopto.NOT_ALLOWED
    assert home.state()["error"] == ""


def test_the_pass_and_the_cookie_go_nowhere_but_the_address_the_user_gave(signed):
    home = signed
    # Panopto names another site for the captions: it is not asked at all.
    home.door.lectures[L9] = lecture(L9, "Lecture 9", 50, 2, captions="https://cdn.elsewhere.test/captions/{id}.srt")
    assert home.places.fetch("panopto", L9) == {"ok": False, "why": panopto.CAPTIONS_REFUSED.format(name="Lecture 9")}
    home.door.lectures[L9]["Urls"]["CaptionDownloadUrl"] = "//cdn.elsewhere.test/captions/c.srt"
    assert home.places.fetch("panopto", L9)["ok"] is False
    # The same host name with something after it is another site too.
    home.door.lectures[L9] = lecture(L9, "Lecture 9", 50, 2, captions="https://school.panopto.test.elsewhere.test/c.srt")
    assert home.places.fetch("panopto", L9)["ok"] is False
    # A download that sends Noir on to another site is not followed, with the pass or without it.
    home.door.lectures[L9] = lecture(L9, "Lecture 9", 50, 2)
    home.door.instead = lambda asked: Reply({}, 302, headers={"Location": "https://cdn.elsewhere.test/c.srt"}) if "GenerateSRT" in asked["url"] else None
    assert home.places.fetch("panopto", L9)["ok"] is False
    assert not [one for one in home.door.asked if "elsewhere" in one["url"]]
    assert all(urlsplit(one["url"]).netloc == "school.panopto.test" for one in home.door.asked)


def test_an_address_panopto_writes_in_other_letters_is_still_the_users_own(signed):
    home = signed
    home.door.lectures[L9]["Urls"]["CaptionDownloadUrl"] = f"HTTPS://School.Panopto.TEST/Panopto/Pages/Transcription/GenerateSRT.ashx?id={L9}"
    real = home.door.__class__.__call__
    home.door.__class__ = type("AnyCase", (home.door.__class__,), {"__call__": lambda self, method, url, **more: real(self, method, url[:27].lower() + url[27:], **more)})
    assert home.places.fetch("panopto", L9)["ok"] is True
    for elsewhere in ("https://school.panopto.test@elsewhere.test/c.srt", "https://school.panopto.test:444/c.srt", "http://school.panopto.test/c.srt", "https://school.panopto.testing/c.srt",
                      "https://school.panopto.test", "https://school.panopto.test\\@elsewhere.test/c.srt"):
        home.door.lectures[L9]["Urls"]["CaptionDownloadUrl"] = elsewhere
        asked = len(home.door.asked)
        assert home.places.fetch("panopto", L9)["ok"] is False and len(home.door.asked) == asked + 1, elsewhere  # the record is asked for; the download never


def test_a_cookie_given_with_a_redirect_is_still_panoptos_own(signed):
    home = signed
    home.door.cookie_only = True
    home.door.instead = lambda asked: Reply({}, 302, headers={"Location": "/Panopto/Pages/Home.aspx"}, cookies={".ASPXAUTH": COOKIE}) if "legacyLogin" in asked["url"] else None
    assert home.places.fetch("panopto", L9)["ok"] is True and home.door.asked[-1]["cookies"] == {".ASPXAUTH": COOKIE}
    home.door.instead = lambda asked: Reply({}, 200) if "legacyLogin" in asked["url"] else None  # no cookie: nothing to enter with
    asked = len(home.door.asked)
    assert home.places.fetch("panopto", L9)["ok"] is False and not [one for one in home.door.asked[asked:] if one["cookies"]]


def test_a_download_is_read_from_its_bytes_as_the_internet_gives_them(signed):
    home = signed

    class Bytes(Reply):
        def __init__(self, raw):
            super().__init__(None, text="not what is read")
            self.content = raw

    class Jar(dict):
        def get_dict(self):
            return dict(self)

    home.door.cookie_only = True
    home.door.instead = lambda asked: (Bytes(SRT.encode("utf-8").replace(b"Good", b"Go\xffod")) if asked["cookies"] else None) if "GenerateSRT" in asked["url"] else \
        Reply({}, cookies=Jar({".ASPXAUTH": COOKIE})) if "legacyLogin" in asked["url"] else None
    got = home.places.fetch("panopto", L9)
    assert got["ok"] is True and got["words"] == 32 and not open(got["path"], encoding="utf-8").read().startswith("\ufeff")


def test_a_download_that_moves_within_the_users_own_panopto_is_followed_a_few_times_and_no_more(signed):
    home = signed
    hops = []

    def moved(asked):
        if "GenerateSRT" in asked["url"] and len(hops) < 2:
            hops.append(asked["url"])
            return Reply({}, 302, headers={"Location": f"/Panopto/Pages/Transcription/GenerateSRT.ashx?id={L9}&hop={len(hops)}"})
        return None

    home.door.instead = moved
    assert home.places.fetch("panopto", L9)["ok"] is True and len(hops) == 2 and home.door.asked[-1]["headers"] == {"Authorization": "Bearer made-up-pass-1"}
    hops.clear()
    home.door.instead = lambda asked: (hops.append(1), Reply({}, 302, headers={"Location": asked["url"]}))[1] if "GenerateSRT" in asked["url"] else None
    assert home.places.fetch("panopto", L9)["ok"] is False and len(hops) == 2 * (panopto.HOPS + 1)  # with the pass, then with the cookie, each given up on


def test_the_same_lecture_fetched_again_is_the_same_file_and_nothing_is_ever_written_over(signed):
    home = signed
    first = home.places.fetch("panopto", L9)["path"]
    assert home.places.fetch("panopto", L9)["path"] == first
    home.door.captions = SRT.replace("164 metres", "171.5 metres")  # the captions were corrected at Panopto since
    second = home.places.fetch("panopto", L9)["path"]
    assert second.endswith("Lecture 9 Water supply networks (2).srt") and "164 metres" in open(first, encoding="utf-8").read() and "171.5 metres" in open(second, encoding="utf-8").read()
    assert home.places.fetch("panopto", L9)["path"] == second
    assert sorted(one.name for one in (home.path.parent / FETCHED / "panopto").iterdir()) == ["Lecture 9 Water supply networks (2).srt", "Lecture 9 Water supply networks.srt"]


def test_a_lectures_name_becomes_a_name_a_file_can_have(signed):
    home = signed
    home.door.lectures[L9] = lecture(L9, 'CON: <Week 9> "Pumps" | part 1/2 ' + "x" * 300, 50, 2)
    got = home.places.fetch("panopto", L9)
    name = got["path"].replace("\\", "/").rsplit("/", 1)[-1]
    assert got["ok"] is True and len(name) <= connections.MAX_FETCHED_NAME + 4 and not set(name) & set('<>:"/\\|?*') and name.endswith(".srt")
    assert len(got["name"]) == panopto.MAX_NAME  # what it is called to the user is Panopto's own name, to a length
    home.door.lectures[L8] = lecture(L8, "   ", 1, 1)
    assert home.places.fetch("panopto", L8)["name"] == "(no name)"


def test_a_disk_that_refuses_is_said_and_nothing_is_added(signed):
    home = signed
    (home.path.parent / FETCHED).write_text("in the way", encoding="utf-8")
    assert home.places.fetch("panopto", L9) == {"ok": False, "why": NOT_KEPT.format(name="Panopto")}


def test_captions_longer_than_any_lecture_are_read_to_a_limit(signed, monkeypatch):
    home = signed
    monkeypatch.setattr(panopto, "MAX_CAPTION_BYTES", 400)
    home.door.captions = SRT + "999\n00:59:00,000 --> 00:59:03,000\nPast the limit.\n" * 50
    got = home.places.fetch("panopto", L9)
    assert got["ok"] is True and len(open(got["path"], encoding="utf-8").read()) <= 400


def test_no_words_for_the_user_ever_hold_a_secret(signed):
    home = signed
    said = [panopto.SIGN_IN_AGAIN, panopto.CAPTIONS_REFUSED, panopto.BAD_CLIENT, panopto.CODE_REFUSED]
    home.door.cookie_only = True
    for instead in (lambda asked: Reply({}, 500), lambda asked: Reply({}, 401), lambda asked: Reply({}, 403), lambda asked: Reply(None, text=LOGIN_PAGE),
                    lambda asked: Reply({}, 302, headers={"Location": f"https://x.test/?token={CLIENT_SECRET}"}), lambda asked: Reply({"Urls": {"CaptionDownloadUrl": f"{BASE}/c?key={COOKIE}"}})):
        home.door.instead = instead
        said += [home.places.material("panopto"), home.places.fetch("panopto", L9), home.places.listing()]
        home.places._held.clear()
    assert not holds_a_secret(said, home.told, home.file())


def test_one_question_at_a_time_goes_to_panopto(signed):
    import threading

    home = signed
    inside, most = [0], [0]
    real = home.door.__class__.__call__

    def slow(self, *told, **more):
        inside[0] += 1
        most[0] = max(most[0], inside[0])
        time.sleep(0.02)
        try:
            return real(self, *told, **more)
        finally:
            inside[0] -= 1

    home.door.__class__ = type("Slow", (home.door.__class__,), {"__call__": slow})
    home.now = NOW + timedelta(hours=2)  # every question must renew the pass first, and a renewing pass works once
    threads = [threading.Thread(target=lambda: home.places.material("panopto")) for _ in range(4)] + [threading.Thread(target=lambda: home.places.fetch("panopto", L9))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
    assert most[0] == 1 and home.state()["error"] == "" and len(home.door.calls("/connect/token")) == 2


# ---------------------------------------------------------------- the code's own pieces


def test_a_reach_keeps_a_changed_secret_even_when_the_password_store_refuses(tmp_path, port):
    class RefusesLater(MemoryKeys):
        refuse = False

        def set(self, name, value):
            if self.refuse:
                raise RuntimeError("no store")
            super().set(name, value)

    home = Home(tmp_path, keys=RefusesLater()).sign_in(port)
    home.keys.refuse = True
    home.now = NOW + timedelta(hours=2)
    assert home.places.material("panopto")["ok"] is True  # renewed; the new renewing pass couldn't be stored
    home.now = NOW + timedelta(hours=4)
    assert home.places.material("panopto")["ok"] is True  # and is still the one used while the app runs
    assert [one["data"].get("refresh_token") for one in home.door.calls("/connect/token")[1:]] == ["made-up-renewing-1", "made-up-renewing-2"]
    assert home.keys.held["panopto:refresh"] == "made-up-renewing-1"


def test_a_pass_with_no_renewing_one_works_for_its_hour_and_then_asks_for_a_sign_in(tmp_path, port):
    door = Panopto()
    home = Home(tmp_path, door=door)
    real = door.__class__.__call__

    def without(self, method, url, **more):
        reply = real(self, method, url, **more)
        if url.endswith("/connect/token") and reply.status_code == 200:
            reply._body.pop("refresh_token")
        return reply

    door.__class__ = type("NoRenewing", (door.__class__,), {"__call__": without})
    home.sign_in(port)
    assert home.keys.held == {"panopto:secret": CLIENT_SECRET} and home.places.material("panopto")["ok"] is True
    home.now = NOW + timedelta(hours=2)
    assert home.places.material("panopto") == {"ok": False, "why": panopto.SIGN_IN_AGAIN}


def test_signed_out_is_a_problem_of_its_own_kind():
    assert issubclass(SignedOut, ConnectionProblem)
    reach = Reach(values={"address": BASE, "client": CLIENT_ID, "secret": CLIENT_SECRET}, now=NOW, door=Panopto())
    with pytest.raises(SignedOut):
        panopto.listed("client", reach)
    assert reach.held == {} and reach.keep("refresh", "x") is None


# ---------------------------------------------------------------- a practice run, and the window's side


def test_a_practice_run_connects_at_once_listens_nowhere_and_keeps_nothing(tmp_path, monkeypatch, port):
    monkeypatch.chdir(tmp_path)
    here = Connections(practice=True)
    done = here.connect("panopto", "client", {"address": "anything.panopto.test", "client": "anything", "secret": "anything"})
    assert done["ok"] is True and done["found"] == "signed in" and "waiting" not in done and "open" not in done and not listening(port)
    state = done["listing"]["connections"][1]["state"]
    assert state["connected"] is True and state["signing"] is None and state["gives"] is True
    listed = here.material("panopto")
    assert [one["name"] for one in listed["items"]] == ["Lecture 9: Water supply networks", "Lecture 8: Pumps and head loss", "Guest talk: Site visit briefing"]
    got = here.fetch("panopto", listed["items"][0]["id"])
    assert got["kind"] == "note" and "path" not in got and got["text"].startswith("Good morning, everyone. This is a made-up lecture") and "-->" not in got["text"] and got["words"] == len(got["text"].split())
    assert here.fetch("panopto", listed["items"][2]["id"])["ok"] is False and list(tmp_path.iterdir()) == [] and isinstance(here._keys, MemoryKeys)


def test_the_window_opens_the_sign_in_in_the_browser_and_the_page_is_never_told_its_address(tmp_path, port, monkeypatch):
    opened = []
    monkeypatch.setattr("webbrowser.open", lambda address: opened.append(address) or True)
    home = Home(tmp_path)
    bridge = Bridge(SavedWorkspace(tmp_path / "workspace.json"), connections=home.places)
    done = bridge.connect("panopto", "client", dict(TYPED))
    assert done["ok"] is True and done["waiting"] is True and done["opened"] is True and "open" not in done
    (address,) = opened
    assert address.startswith(f"{BASE}/Panopto/oauth2/connect/authorize?") and address not in json.dumps(done) and CLIENT_SECRET not in address
    again = bridge.sign_in_place("panopto")
    assert again["opened"] is True and "open" not in again and opened == [address, address]
    assert bridge.stop_connecting("panopto")["connections"][1]["state"]["signing"] is None and until(lambda: not listening(port))
    # Signed in, the page asks for the list and for one lecture, and is handed a place on this computer.
    state = parse_qs(urlsplit(home.begin()[0]).query)["state"][0]
    home.come_back(port, state)
    assert [one["id"] for one in bridge.material("panopto")["items"]] == [L9, L8, GUEST]
    got = bridge.fetch_material("panopto", L9)
    assert got["kind"] == "file" and bridge.describe([got["path"]])[0]["ok"] is True and bridge.describe([got["path"]])[0]["kind"] == "file"
    assert not (tmp_path / "workspace.json").exists()  # nothing of a connection is the workspace's


def test_a_browser_that_would_not_open_is_said_to_the_page(tmp_path, port, monkeypatch):
    monkeypatch.setattr("webbrowser.open", lambda address: False)
    home = Home(tmp_path)
    done = Bridge(SavedWorkspace(None), connections=home.places).connect("panopto", "client", dict(TYPED))
    assert done["waiting"] is True and done["opened"] is False
    home.places.stop()
    assert until(lambda: not listening(port))


def test_what_a_task_is_handed_from_a_fetched_lecture_is_its_words(signed):
    """The file a lecture was fetched as is one the engine reads as captions, whole."""
    from concierge.agents.files import CAPTIONS, SUPPORTED

    got = signed.places.fetch("panopto", L9)
    assert got["path"].endswith(".srt") and ".srt" in CAPTIONS and ".srt" in SUPPORTED
