"""A lecture read straight from Panopto, in the real window (20 December 2026).

The real window, the real bridge, Noir's real Connections and the real engine with the built-in model,
on a temporary data folder. Panopto is played by a stand-in on this computer only (127.0.0.1): a made-up
API client, made-up lectures, and the made-up lecture of step 3 as the captions of one of them. The
stand-in behaves as Panopto's own description says it does: its sign-in sends the browser back to
http://localhost:9127/redirect with a code, the code is exchanged for a pass and one that renews it,
and a captions download wants Panopto's cookie, not the pass.

Nothing here reaches the internet. The computer's real password store is never touched: the play's is
memory (MemoryKeys), and the second window is given what the first one held, as Windows' own store would
have kept it. No browser is opened: where Noir would open the user's browser the address is written
down, and the play itself then asks the stand-in what a browser would, and is sent back to this
computer as a browser would be. The form's Copy buttons are not pressed: they would write over the
clipboard of whoever is at the computer.

    python real_window.py            # plays both windows, one after the other, and writes real_window.json

The page's own buttons are pressed and its own boxes filled by script; no real mouse or keys. The
pictures and the record are put here only when both windows played to the end with every check holding.
"""
import ctypes
import html
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

if len(sys.argv) < 4:
    # The parent: a data folder and a port of its own for the stand-in, then the two windows, each in a program of its own.
    home = tempfile.mkdtemp(prefix="noir-school-panopto-")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    made = Path(tempfile.mkdtemp(prefix="noir-school-panopto-made-"))
    report = {"home": home, "the stand-in Panopto": f"http://127.0.0.1:{port}"}
    for part in ("first", "again"):
        done = subprocess.run([sys.executable, __file__, part, home, str(port), str(made)], capture_output=True, text=True, encoding="utf-8", timeout=1500)
        found = made / f"real_window_{part}.json"
        report[part] = json.loads(found.read_text(encoding="utf-8")) if found.exists() else {"error": done.stderr[-3000:]}
        if found.exists():
            found.unlink()
        if done.returncode or report[part].get("error") or not report[part].get("every check holds"):
            report[part]["stderr"] = done.stderr[-3000:]
            break
    whole = all(report.get(part, {}).get("every check holds") for part in ("first", "again"))
    if whole:  # only a play that went to its end takes the place of what is here
        for file in sorted(made.glob("*.png")) + sorted(made.glob("*.md")):
            shutil.copyfile(file, HERE / file.name)
        (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    else:
        (made / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    brief = {part: {key: value for key, value in report.get(part, {}).items() if key not in ("steps", "trace", "asked of the stand-in")} for part in ("first", "again")}
    print(json.dumps(brief, indent=1, ensure_ascii=False))
    print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {made}")
    sys.exit(0 if whole else 1)

PART, HOME, PORT, MADE = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge import connections as noirs  # noqa: E402
from concierge.agents.files import captions_text  # noqa: E402
from concierge.connections import Connections, MemoryKeys, connections_path, panopto  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

BASE = f"http://127.0.0.1:{PORT}"
REDIRECT = panopto.redirect()  # http://localhost:9127/redirect, as the form tells the user to type it into Panopto
CLIENT, SECRET, COOKIE = "made-up-client-for-the-play", "made-up-secret-for-the-play-7719", "made-up-cookie-for-the-play-2204"
HIDDEN = (SECRET, COOKIE, "made-up-pass-", "made-up-renewing-", "made-up-code-")  # nothing of these may be on Noir's disk or in the page
OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)
report = {"part": PART, "steps": [], "pictures": {}, "checks": {}}
q = json.dumps
NOW = datetime.now().astimezone()
LECTURE = (HERE.parent / "step-3" / "lecture.txt").read_text(encoding="utf-8").strip()  # step 3's made-up lecture: read, never changed


def as_srt(text: str) -> str:
    """The lecture as Panopto's caption download gives one: numbered, with times, three seconds a line."""
    clock = lambda seconds: f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d},000"  # noqa: E731
    return "\r\n".join(f"{at + 1}\r\n{clock(at * 3)} --> {clock(at * 3 + 3)}\r\n{line}\r\n" for at, line in enumerate(text.split("\n")))


SRT = as_srt(LECTURE)
SAID = len(captions_text(SRT).split())  # what the captions say, by the app's own reader
L9, L8, GUEST = "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222", "33333333-3333-4333-8333-333333333333"
LOGIN_PAGE = "<!DOCTYPE html><html><head><title>Sign in</title></head><body>Sign in to Panopto to continue.</body></html>"

# ------------------------------------------------------------ the stand-in Panopto

STATE = MADE / "standin.json"  # the stand-in's own memory between the two windows: which renewing pass it still takes
standin = {"asked": [], "decline": False, "codes": set(), "good": set(), "renewing": "", "n": 0}
if STATE.exists():
    standin.update(json.loads(STATE.read_text(encoding="utf-8")))


def lecture(ident, name, minutes, days, captions=True):
    return {"Id": ident, "Name": name, "Duration": minutes * 60 + 12, "StartTime": (NOW - timedelta(days=days)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "FolderDetails": {"Id": "made-up-folder", "Name": "CIVE 310 (made up)"},
            "Urls": {"ViewerUrl": f"{BASE}/Panopto/Pages/Viewer.aspx?id={ident}", "CaptionDownloadUrl": f"{BASE}/Panopto/Pages/Transcription/GenerateSRT.ashx?id={ident}&language=English_USA" if captions else None}}


LECTURES = {L9: lecture(L9, "Lecture 9: Water supply networks", 50, 2), L8: lecture(L8, "Lecture 8: Pumps and head loss", 48, 4), GUEST: lecture(GUEST, "Guest talk: Site visit briefing", 35, 9, captions=False)}


def grant():
    standin["n"] += 1
    standin["renewing"] = f"made-up-renewing-{standin['n']}"
    standin["good"].add(f"made-up-pass-{standin['n']}")
    STATE.write_text(json.dumps({"renewing": standin["renewing"], "n": standin["n"]}), encoding="utf-8")
    return {"access_token": f"made-up-pass-{standin['n']}", "expires_in": 3600, "token_type": "Bearer", "refresh_token": standin["renewing"]}


class Panopto(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, code, body, kind="application/json", more=None):
        raw = (body if isinstance(body, str) else json.dumps(body)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        for name, value in (more or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(raw)

    def carried(self):
        # What is written down of a request never holds a pass or a cookie: only whether one came, and whether it was the right one.
        given, cookie = self.headers.get("Authorization", ""), self.headers.get("Cookie", "")
        return ("right" if given.startswith("Bearer ") and given[7:] in standin["good"] else "wrong" if given else "none"), ("right" if f".ASPXAUTH={COOKIE}" in cookie else "wrong" if cookie else "none")

    def do_GET(self):
        parts = urlsplit(self.path)
        path, query = parts.path, {name: told[0] for name, told in parse_qs(parts.query).items()}
        if path == "/Panopto/oauth2/connect/authorize":
            # Panopto's own sign-in page. The stand-in "signs the user in" at once and sends the browser back, as Panopto does once they have.
            fine = query.get("client_id") == CLIENT and query.get("redirect_uri") == REDIRECT and query.get("response_type") == "code" and "offline_access" in query.get("scope", "").split()
            standin["asked"].append({"path": path, "by": "the play, as a browser", "client": "right" if query.get("client_id") == CLIENT else "wrong", "redirect": query.get("redirect_uri", ""),
                                     "scope": query.get("scope", ""), "state": bool(query.get("state")), "the secret is in the address": SECRET in self.path})
            if not fine:
                return self.answer(400, "<html><body>Panopto doesn't know that API client.</body></html>", "text/html")
            if standin["decline"]:
                return self.answer(302, "", more={"Location": f"{REDIRECT}?{urlencode({'error': 'access_denied', 'state': query.get('state', '')})}"})
            code = f"made-up-code-{secrets.token_hex(6)}"
            standin["codes"].add(code)
            return self.answer(302, "", more={"Location": f"{REDIRECT}?{urlencode({'code': code, 'state': query.get('state', '')})}"})
        carried, cookie = self.carried()
        standin["asked"].append({"path": path, "pass": carried, "cookie": cookie, **({"id": query.get("id", "")} if "id" in query else {})})
        if path == "/Panopto/Pages/Transcription/GenerateSRT.ashx":
            if cookie != "right":  # a download wants Panopto's own cookie: with the pass alone, the sign-in page comes back
                return self.answer(200, LOGIN_PAGE, "text/html")
            return self.answer(200, SRT, "text/plain; charset=utf-8") if query.get("id") in (L9, L8) else self.answer(404, "", "text/plain")
        if carried != "right":
            return self.answer(401, {"Error": {"Message": "Unauthorized"}})
        if path == "/Panopto/api/v1/auth/legacyLogin":
            return self.answer(200, {}, more={"Set-Cookie": f".ASPXAUTH={COOKIE}; Path=/; HttpOnly"})
        if path == "/Panopto/api/v1/users/me/sessions/viewed":
            return self.answer(200, {"Results": [{name: value for name, value in one.items() if name != "Urls"} for one in LECTURES.values()]})  # the list has no caption links, as Panopto's has none
        if path.startswith("/Panopto/api/v1/sessions/"):
            one = LECTURES.get(path.rsplit("/", 1)[-1].lower())
            return self.answer(200, one) if one else self.answer(404, {})
        return self.answer(404, {})

    def do_POST(self):
        path = urlsplit(self.path).path
        told = {name: value[0] for name, value in parse_qs(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8")).items()}
        client = "right" if told.get("client_id") == CLIENT and told.get("client_secret") == SECRET else "wrong"
        standin["asked"].append({"path": path, "grant": told.get("grant_type", ""), "client": client})
        if path != "/Panopto/oauth2/connect/token":
            return self.answer(404, {})
        if client != "right":
            return self.answer(400, {"error": "invalid_client"})
        if told.get("grant_type") == "authorization_code" and told.get("code") in standin["codes"] and told.get("redirect_uri") == REDIRECT:
            standin["codes"].discard(told["code"])
            return self.answer(200, grant())
        if told.get("grant_type") == "refresh_token" and told.get("refresh_token") and told["refresh_token"] == standin["renewing"]:
            return self.answer(200, grant())
        return self.answer(400, {"error": "invalid_grant"})


server = ThreadingHTTPServer(("127.0.0.1", PORT), Panopto)
threading.Thread(target=server.serve_forever, daemon=True).start()
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def browser(address):
    """What the user's browser does once they have signed in on Panopto's page: it asks Panopto, which sends it back
    to this computer, where Noir is waiting. Hands back where it ended and what the page there says."""
    try:
        with NO_PROXY.open(address, timeout=20) as reply:
            ended, status, raw = reply.geturl(), reply.status, reply.read().decode("utf-8")
    except urllib.error.HTTPError as refused:
        ended, status, raw = refused.geturl(), refused.code, refused.read().decode("utf-8", "replace")
    except OSError as error:
        return {"ended at": "", "status": 0, "page": f"nobody answered: {type(error).__name__}"}
    there = urlsplit(ended)
    return {"ended at": f"{there.scheme}://{there.netloc}{there.path}", "status": status, "page": " ".join(html.unescape(re.sub(r"<[^>]+>", " ", raw)).split())}


def listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except OSError:
        return False


# ------------------------------------------------------------ reading and pressing the page

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason)));"
SIDE = """(() => { const one = [...document.querySelectorAll('#sidebar .nav-item')].find((x) => x.innerText.trim() === %s); if (!one) return 'no such line'; one.click(); return 'pressed'; })()"""
CARDS = """(() => { const t = %s; return JSON.stringify([...document.querySelectorAll('.conn')].map((card) => ({ name: t(card.querySelector('h2')), status: t(card.querySelector('.status')),
  facts: [...card.querySelectorAll('.fact')].map((f) => t(f)), said: [...card.querySelectorAll('.part-quiet, .notice')].map((p) => t(p)), buttons: [...card.querySelectorAll('button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')) }))); })()""" % T
PRESS = """(() => { const one = [...document.querySelectorAll(%s)].find((x) => x.innerText.trim() === %s); if (!one) return 'no such button'; if (one.disabled) return 'off'; one.click(); return 'pressed'; })()"""
FORM = """(() => { const t = %s, pane = document.querySelector('#layer .dialog'); if (!pane) return JSON.stringify(null);
  return JSON.stringify({ title: t(pane.querySelector('h2')), ways: pane.querySelectorAll('.choice').length,
    fields: [...pane.querySelectorAll('.field')].filter((f) => f.querySelector('input')).map((f) => ({ label: t(f.querySelector('.field-label')), hint: t(f.querySelector('.field-hint')), box: f.querySelector('input').type,
      filled: f.querySelector('input').type === 'password' ? Boolean(f.querySelector('input').value) : f.querySelector('input').value })),
    make: [...pane.querySelectorAll('.conn-make')].map((m) => ({ says: t(m.querySelector('p')), copy: [...m.querySelectorAll('.conn-copy')].map((r) => [t(r.querySelector('.fact-label')), t(r.querySelector('.fact-value')), t(r.querySelector('button'))]) })),
    facts: [...pane.querySelectorAll('.conn-told .fact')].map((f) => t(f)), said: [...pane.querySelectorAll('p.part-quiet')].filter((p) => !p.hidden && !p.closest('.conn-make')).map((p) => t(p)),
    buttons: [...pane.querySelectorAll('.dialog-foot button')].map((b) => t(b)) }); })()""" % T
TYPE = """(() => { const field = [...document.querySelectorAll('#layer .dialog .field')].find((f) => f.querySelector('.field-label') && f.querySelector('.field-label').innerText.trim() === %s);
  if (!field) return 'no such box'; field.querySelector('input').value = %s; return 'filled'; })()"""
STATUS = "(() => { const card = [...document.querySelectorAll('.conn')].find((c) => c.querySelector('h2').innerText.trim() === 'Panopto'); return card ? card.querySelector('.status').innerText.trim() : ''; })()"
TOAST = "(() => { const box = document.getElementById('toast'); return box && !box.hidden ? box.innerText.trim() : ''; })()"
HOLDS = """(() => { const hidden = %s, has = (text) => hidden.filter((one) => text.includes(one));
  return JSON.stringify({ told: has(JSON.stringify(window.noir.connections.told() || {})), page: has(document.documentElement.innerHTML),
    workspace: has(JSON.stringify([window.noir.store.all('agents'), window.noir.store.all('tasks'), window.noir.store.all('resources'), window.noir.store.all('runs')])) }); })()""" % q(list(HIDDEN))
BRIEF = """(() => { const t = %s, pane = document.querySelector('#layer .brief'); if (!pane) return JSON.stringify(null);
  const b = (root) => (root ? [...root.querySelectorAll('button')].map((x) => t(x) + (x.disabled ? ' (off)' : '') + (x.getAttribute('aria-pressed') === 'true' ? ' (on)' : '')) : []);
  return JSON.stringify({ skills: b(pane.querySelector('.skill-row')), works: [...pane.querySelectorAll('.brief-mats .mrow:not(.keep)')].map((row) => t(row.querySelector('.mrow-words'))), adders: b(pane.querySelector('.dropzone')),
    keep: t(pane.querySelector('.mrow.keep .mrow-words')), agents: [...pane.querySelectorAll('.fit-card')].map((card) => t(card.querySelector('.fit-words')) + (card.getAttribute('aria-pressed') === 'true' ? ' (chosen)' : '')),
    says: t(pane.querySelector('.brief-foot .next')), foot: b(pane.querySelector('.brief-foot')) }); })()""" % T
PANEL = """(() => { const t = %s, row = document.querySelector('#layer .brief .place-row'); if (!row) return JSON.stringify(null);
  return JSON.stringify({ labels: [...row.querySelectorAll('span.label')].map((x) => x.textContent.trim()), items: [...row.querySelectorAll('.place-item')].map((b) => [t(b.children[0]), t(b.children[1]), b.title, b.disabled ? 'off' : 'on']),
    said: [...row.querySelectorAll('p.part-quiet')].map((p) => t(p)), bad: [...row.querySelectorAll('p.bad')].map((p) => t(p)), box: row.querySelector('input').placeholder,
    buttons: [...row.querySelectorAll('button:not(.place-item)')].map((b) => t(b) + (b.disabled ? ' (off)' : '')) }); })()""" % T
ITEM = """(() => { const one = [...document.querySelectorAll('#layer .brief .place-item')].find((b) => b.children[0].innerText.trim() === %s); if (!one) return 'no such lecture'; if (one.disabled) return 'off'; one.click(); return 'pressed'; })()"""
RUN = """(() => { const s = window.noir.store, run = s.runsOf(%s)[0]; if (!run) return JSON.stringify(null);
  return JSON.stringify({ state: run.state, way: run.way || '', seconds: run.seconds || 0, cause: run.cause || '', error: run.error || '', stages: (run.stages || []).map((one) => one.label),
    steps: (run.steps || []).map((step) => step.text), words: (run.text || '').split(/\\s+/).filter(Boolean).length, lead: (run.text || '').split('\\n\\n')[0],
    read: ((run.coverage || {}).sources || []).map((one) => [one.name, one.read, one.words, one.parts || 0]) }); })()"""
TASK = """(() => { const s = window.noir.store, one = s.task(%s); if (!one) return JSON.stringify(null); const all = s.artifactsOf(one.id);
  return JSON.stringify({ title: one.title, status: one.status, skill: one.skill ? one.skill.id : '', goesWith: s.attached(one.id).map((x) => [x.name, x.kind, x.where || '']),
    versions: all.map((x) => ({ state: x.state, parts: x.parts || 0 })) }); })()"""
NEWEST = "(() => { const s = window.noir.store, mine = s.tasksIn(window.noir.starter.home().id).filter((one) => one.skill); return mine.length ? mine[mine.length - 1].id : ''; })()"
REVIEW = """(() => { const t = %s; const bar = document.querySelector('.review-bar'); if (!bar) return JSON.stringify(null);
  return JSON.stringify({ title: t(bar.querySelector('.review-title h1')), bar: [...bar.querySelectorAll('button')].map((x) => t(x) + (x.disabled ? ' (off)' : '')),
    opens: (document.querySelector('.review-main .prose') || { innerText: '' }).innerText.slice(0, 400), headings: document.querySelectorAll('.review-main .prose h3').length,
    points: document.querySelectorAll('.review-main .prose li').length, sources: [...document.querySelectorAll('.review-side .source, .review-side .mat')].map((x) => t(x)).slice(0, 4) }); })()""" % T

closed = threading.Event()  # set when the window goes, by the play's own end or by a hand


def js(window, code):
    if closed.is_set():
        raise RuntimeError("the window was closed before the play ended")
    return window.evaluate_js(code)


def got(window, code):
    value = js(window, code)
    try:
        return json.loads(value) if isinstance(value, str) else value
    except ValueError:
        return value


def wait_for(window, code, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        if js(window, code):
            return True
        time.sleep(0.25)
    return False


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name, dimmed=False):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Kept only when
    it is in the page's own colours; with a dialog open the page behind is dimmed, so there it must be dark all over."""
    user, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    for call, takes, gives in ((user.GetWindowDC, [wintypes.HWND], wintypes.HDC), (gdi.CreateCompatibleDC, [wintypes.HDC], wintypes.HDC),
                               (gdi.CreateCompatibleBitmap, [wintypes.HDC, ctypes.c_int, ctypes.c_int], wintypes.HBITMAP),
                               (gdi.SelectObject, [wintypes.HDC, wintypes.HGDIOBJ], wintypes.HGDIOBJ), (user.PrintWindow, [wintypes.HWND, wintypes.HDC, wintypes.UINT], wintypes.BOOL),
                               (gdi.GetDIBits, [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT], ctypes.c_int),
                               (gdi.DeleteObject, [wintypes.HGDIOBJ], wintypes.BOOL), (gdi.DeleteDC, [wintypes.HDC], wintypes.BOOL),
                               (user.ReleaseDC, [wintypes.HWND, wintypes.HDC], ctypes.c_int)):
        call.argtypes, call.restype = takes, gives
    handle = window.native.Handle.ToInt64()
    rect = wintypes.RECT()
    user.GetWindowRect(handle, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    screen = user.GetWindowDC(handle)
    memory = gdi.CreateCompatibleDC(screen)
    bitmap = gdi.CreateCompatibleBitmap(screen, width, height)
    gdi.SelectObject(memory, bitmap)
    drawn = user.PrintWindow(handle, memory, 2)  # 2: the whole window as it draws itself, whatever is in front of it
    header = BitmapHeader(ctypes.sizeof(BitmapHeader), width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
    pixels = ctypes.create_string_buffer(width * height * 4)
    gdi.GetDIBits(memory, bitmap, 0, height, pixels, ctypes.byref(header), 0)
    gdi.DeleteObject(bitmap), gdi.DeleteDC(memory), user.ReleaseDC(handle, screen)
    image = Image.frombuffer("RGB", (width, height), pixels, "raw", "BGRX", 0, 1)
    dots = list(image.resize((160, 100), Image.NEAREST).get_flattened_data())
    own = sum(1 for dot in dots if dot in OWN) / len(dots)
    dark = sum(1 for dot in dots if max(dot) < 70) / len(dots)
    keep = bool(drawn) and (own > 0.5 or (dimmed and dark > 0.85))
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "share in the page's own colours": round(own, 2), "share that is dark": round(dark, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")


def note(what, seen):
    report["steps"].append({"what": what, "seen": seen})
    return seen


def press(window, where, label, wait=0.6):
    pressed = js(window, PRESS % (q(where), q(label)))
    time.sleep(wait)
    return pressed


def go(window, where):
    js(window, f"window.noir.app.go({q(where)})")
    time.sleep(0.7)


def panopto_card(window):
    return next((card for card in got(window, CARDS) if card["name"] == "Panopto"), None)


def on_disk():
    """Every file in Noir's data folder that holds anything the play must keep hidden."""
    found = {}
    for path in sorted(HOME.rglob("*")):
        if path.is_file():
            text = path.read_bytes().decode("utf-8", "replace")
            held = [one for one in HIDDEN if one in text]
            if held:
                found[str(path.relative_to(HOME)).replace("\\", "/")] = held
    return found


def kept():
    path = connections_path()
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def fetched():
    folder = connections_path().parent / "fetched" / "panopto"
    return sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []


def asked_since(mark):
    return standin["asked"][mark:]


def open_brief(window, skill=True):
    space = js(window, "window.noir.starter.home().id")
    go(window, f"space/{space}")
    js(window, "document.querySelector('.askbar').click()")
    wait_for(window, "document.querySelector('#layer .brief .dropzone') ? 'yes' : ''", 10)
    if skill:
        wait_for(window, "document.querySelector('#layer .brief .skill-row') ? 'yes' : ''", 10)
        press(window, "#layer .brief .skill-row button", "Lecture notes")
    wait_for(window, "[...document.querySelectorAll('#layer .brief .dropzone button')].some((b) => b.innerText.trim() === 'From Panopto') ? 'yes' : ''", 10)


def sign_in_from_form(window, secret):
    for label, value in (("Your school's Panopto address", BASE), ("Client ID", CLIENT), ("Client Secret", secret)):
        js(window, TYPE % (q(label), q(value)))
    pressed = js(window, PRESS % (q("#layer .dialog-foot button"), q("Sign in to Panopto")))
    wait_for(window, f"({STATUS}) === 'Waiting for your sign-in' ? 'yes' : ''", 10)
    return pressed


# ------------------------------------------------------------ the first window


def first(window, places, keys, opened):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.2)
    report["opened on"] = js(window, "window.noir.app.route()")
    js(window, "window.noir.starter.skipAll()")  # the introduction's card is not what is played here

    # 1. the Connections page: two places, neither connected, and nobody was asked anything
    note("Connections in the side list", js(window, SIDE % q("Connections")))
    time.sleep(0.9)
    # The page lists the places the work lives first, then what the agents run on (models.js): only the places are this play's.
    cards = [card for card in note("the page", got(window, CARDS)) if card["name"] in ("Canvas", "Panopto")]
    picture(window, "1_connections_two_places")
    check["1. nothing connected"] = {"cards": [[card["name"], card["status"], card["buttons"]] for card in cards], "asked of the stand-in": len(standin["asked"]), "file": kept(), "port 9127 is listened on": listening(panopto.PORT),
                                     "holds": [[card["name"], card["status"], card["buttons"]] for card in cards] == [["Canvas", "Not connected", ["Connect Canvas"]], ["Panopto", "Not connected", ["Connect Panopto"]]]
                                     and not standin["asked"] and kept() is None and not listening(panopto.PORT)}

    # 2. the form: what to make in Panopto, with the values to type there, above the boxes for what Panopto then shows
    note("Connect Panopto", press(window, ".conn button", "Connect Panopto"))
    form = note("the form", got(window, FORM))
    picture(window, "2_connect_panopto_form", dimmed=True)
    check["2. the form"] = {"form": form,
                            "holds": form["title"] == "Connect Panopto" and form["ways"] == 0 and [(f["label"], f["box"], f["filled"]) for f in form["fields"]] == [("Your school's Panopto address", "text", ""), ("Client ID", "text", ""), ("Client Secret", "password", False)]
                            and len(form["make"]) == 1 and "API Clients" in form["make"][0]["says"]
                            and form["make"][0]["copy"] == [["Client type", "Server-side Web Application", "Copy"], ["Redirect URL", REDIRECT, "Copy"], ["CORS Origin URL", "https://localhost", "Copy"]]
                            and form["buttons"] == ["Cancel", "Sign in to Panopto"] and any("never sees your password" in said for said in form["said"]) and any(fact.startswith("Leaves this computer") for fact in form["facts"])}

    # 3. Sign in: the browser is opened at Panopto's own page, the card waits, and nothing is kept
    standin["decline"] = True
    pressed = note("Sign in to Panopto", sign_in_from_form(window, SECRET))
    time.sleep(0.5)
    toast, card = js(window, TOAST), note("the card while it waits", panopto_card(window))
    picture(window, "3_waiting_for_the_sign_in")
    address = opened[-1] if opened else ""
    there = urlsplit(address)
    check["3. waiting for the browser"] = {"pressed": pressed, "toast": toast, "card": card, "opened in the browser": f"{there.scheme}://{there.netloc}{there.path}", "addresses opened": len(opened),
                                           "the secret is in that address": SECRET in address, "form still open": bool(got(window, FORM)), "password store": sorted(keys.held), "file": kept(), "on disk": on_disk(),
                                           "asked of the stand-in": len(standin["asked"]), "port 9127 is listened on": listening(panopto.PORT),
                                           "holds": pressed == "pressed" and toast.startswith("Sign in to Panopto in your browser.") and card["status"] == "Waiting for your sign-in"
                                           and card["buttons"] == ["Open the sign-in again", "Stop waiting"] and any("Nothing is kept until you have." in said for said in card["said"])
                                           and f"{there.scheme}://{there.netloc}{there.path}" == f"{BASE}/Panopto/oauth2/connect/authorize" and len(opened) == 1 and SECRET not in address
                                           and not got(window, FORM) and keys.held == {} and kept() is None and on_disk() == {} and not standin["asked"] and listening(panopto.PORT)}

    # 4. the sign-in is declined at Panopto: the browser is told to go back to Noir, the card says why, and nothing was kept
    came = note("the browser, sent back by Panopto", browser(address))
    wait_for(window, f"({STATUS}) === 'Not connected' ? 'yes' : ''", 10)
    time.sleep(0.4)
    card = note("the card after a declined sign-in", panopto_card(window))
    picture(window, "4_sign_in_declined")
    time.sleep(0.8)
    check["4. a sign-in that came to nothing"] = {"browser": came, "card": card, "password store": sorted(keys.held), "file": kept(), "asked of the stand-in": [one["path"] for one in standin["asked"]],
                                                  "port 9127 is listened on": listening(panopto.PORT),
                                                  "holds": came["ended at"] == REDIRECT and came["status"] == 200 and noirs.CAME_BACK_BADLY in came["page"] and "access_denied" not in came["page"]
                                                  and card["status"] == "Not connected" and "Panopto didn't sign you in. Nothing was kept." in card["said"] and card["buttons"] == ["Connect Panopto"]
                                                  and keys.held == {} and kept() is None and [one["path"] for one in standin["asked"]] == ["/Panopto/oauth2/connect/authorize"] and not listening(panopto.PORT)}

    # 5. signed in: the code is exchanged once, the secrets go to the password store and nowhere else, and the card says so by itself
    standin["decline"] = False
    mark = len(standin["asked"])
    note("Connect Panopto, again", press(window, ".conn button", "Connect Panopto"))
    pressed = sign_in_from_form(window, SECRET)
    came = note("the browser, sent back by Panopto", browser(opened[-1]))
    wait_for(window, f"({STATUS}) === 'Connected' ? 'yes' : ''", 15)
    toast = js(window, TOAST)
    time.sleep(0.6)
    card = note("the card, connected", panopto_card(window))
    picture(window, "5_connected")
    time.sleep(0.6)
    holds = got(window, HOLDS)
    check["5. signed in"] = {"pressed": pressed, "browser": came, "toast": toast, "card": card, "password store": sorted(keys.held), "file": kept(), "on disk": on_disk(), "in the page": holds,
                             "asked of the stand-in": asked_since(mark), "port 9127 is listened on": listening(panopto.PORT),
                             "holds": came["ended at"] == REDIRECT and noirs.CAME_BACK.format(name="Panopto") in came["page"] and toast == "Panopto is connected." and card["status"] == "Connected"
                             and card["buttons"] == ["Change", "Disconnect"] and any(fact.startswith("Connected by") and f"127.0.0.1:{PORT}" in fact for fact in card["facts"])
                             and any(fact.startswith("For a task") and "From Panopto" in fact for fact in card["facts"]) and not any(fact.startswith("Last read") for fact in card["facts"])
                             and sorted(keys.held) == ["panopto:refresh", "panopto:secret"] and keys.held["panopto:secret"] == SECRET and keys.held["panopto:refresh"] == standin["renewing"]
                             and kept()["connections"]["panopto"]["values"] == {"address": BASE, "client": CLIENT} and on_disk() == {} and holds == {"told": [], "page": [], "workspace": []}
                             and [(one["path"], one.get("grant", ""), one.get("client", "")) for one in asked_since(mark)] == [("/Panopto/oauth2/connect/authorize", "", "right"), ("/Panopto/oauth2/connect/token", "authorization_code", "right")]
                             and asked_since(mark)[0]["the secret is in the address"] is False and asked_since(mark)[0]["redirect"] == REDIRECT and not listening(panopto.PORT)}

    # 6. the Brief: "From Panopto" is offered, and its list is asked for only when it is opened
    mark = len(standin["asked"])
    open_brief(window)
    before = note("the Brief", got(window, BRIEF))
    asked_before = len(asked_since(mark))
    note("From Panopto", press(window, "#layer .brief .dropzone button", "From Panopto", 0.2))
    wait_for(window, "document.querySelector('#layer .brief .place-item') ? 'yes' : ''", 15)
    panel = note("Panopto's list", got(window, PANEL))
    picture(window, "6_brief_from_panopto", dimmed=True)
    check["6. the lectures watched"] = {"adders": before["adders"], "asked before the list was opened": asked_before, "panel": panel, "asked of the stand-in": asked_since(mark),
                                        "holds": before["adders"][-1] == "From Panopto" and asked_before == 0 and [item[0] for item in panel["items"]] == ["Lecture 9: Water supply networks", "Lecture 8: Pumps and head loss", "Guest talk: Site visit briefing"]
                                        and [item[1].split(" · ")[-1] for item in panel["items"]] == ["50 min", "48 min", "35 min"] and all(item[3] == "on" for item in panel["items"])
                                        and panel["labels"] == ["Lectures you've watched, newest first", "Or paste a lecture's link"] and panel["buttons"] == ["Add", "Cancel"]
                                        and [(one["path"], one["pass"]) for one in asked_since(mark)] == [("/Panopto/api/v1/users/me/sessions/viewed", "right")]}

    # 7. a lecture with no captions is said so; one with captions is fetched when it is picked, and kept as a file in Noir's own folder
    note("the guest talk", js(window, ITEM % q("Guest talk: Site visit briefing")))
    wait_for(window, "document.querySelector('#layer .brief .place-row p.bad') ? 'yes' : ''", 15)
    refused = note("the list after a lecture with no captions", got(window, PANEL))
    mark = len(standin["asked"])
    note("lecture 9", js(window, ITEM % q("Lecture 9: Water supply networks")))
    wait_for(window, "!document.querySelector('#layer .brief .place-row') && document.querySelector('#layer .brief .brief-mats .mrow:not(.keep)') ? 'yes' : ''", 20)
    brief = note("the Brief with the lecture", got(window, BRIEF))
    picture(window, "7_brief_lecture_added", dimmed=True)
    file = connections_path().parent / "fetched" / "panopto" / "Lecture 9 Water supply networks.srt"
    on_the_way = [(one["path"].rsplit("/", 1)[-1], one["pass"], one["cookie"]) for one in asked_since(mark)]
    check["7. one lecture's captions, fetched"] = {"refused": refused["bad"], "works from": brief["works"], "fetched": fetched(), "the file is the captions": file.is_file() and file.read_bytes() == SRT.encode("utf-8"),
                                                    "asked of the stand-in": on_the_way, "on disk": on_disk(),
                                                    "holds": refused["bad"] == ["“Guest talk: Site visit briefing” has no captions in Panopto, so there are no words to read."] and len(refused["items"]) == 3
                                                    and brief["works"] == [f"Lecture 9: Water supply networks | Captions from Panopto · 50 min · {SAID} words. Read just now and kept on this computer. It will be added to this Space."]
                                                    and fetched() == ["Lecture 9 Water supply networks.srt"] and file.read_bytes() == SRT.encode("utf-8")
                                                    # the record, the download with the pass (Panopto's sign-in page comes back), Panopto's cookie asked for, the download with the cookie and no pass
                                                    and on_the_way == [(L9, "right", "none"), ("GenerateSRT.ashx", "right", "none"), ("legacyLogin", "right", "none"), ("GenerateSRT.ashx", "none", "right")] and on_disk() == {}}

    # 8. started: the engine reads the fetched captions whole, part by part, with the built-in model
    press(window, "#layer .brief .mrow.keep button", "Don’t keep a file")
    wait_for(window, "(() => { const next = document.querySelector('#layer .brief-foot .next'); return next && /starts at once/.test(next.innerText) ? 'yes' : ''; })()", 15)
    ready = note("the Brief before the start", got(window, BRIEF))
    started = press(window, "#layer .brief-foot button", "Start now", 1.0)
    task = js(window, NEWEST)
    wait_for(window, "(() => { const runs = window.noir.store.runsOf(%s); return runs.length && runs[0].ended ? 'yes' : ''; })()" % q(task), 600)
    time.sleep(0.8)
    run, about = note("the run at its end", got(window, RUN % q(task))), note("the task", got(window, TASK % q(task)))
    js(window, f"window.noir.app.review({q(task)})")
    wait_for(window, "document.querySelector('.review-main .prose') ? 'yes' : ''", 10)
    time.sleep(0.5)
    review = note("the review", got(window, REVIEW))
    picture(window, "8_review_notes")
    noting = [step for step in (run or {}).get("steps", []) if step.startswith("Noting part")]
    result = js(window, "(() => { const s = window.noir.store, all = s.artifactsOf(%s); return all.length ? all[0].text : ''; })()" % q(task))
    if result:
        (MADE / "notes-from-the-window.md").write_text(result, encoding="utf-8")
    check["8. notes from the fetched lecture"] = {"says": ready["says"], "agents": ready["agents"], "pressed": started, "state": run["state"], "seconds": run["seconds"], "stages": run["stages"], "parts": len(noting), "read": run["read"],
                                                   "lead": run["lead"], "words": run["words"], "task": about, "review": {"bar": review["bar"], "headings": review["headings"], "points": review["points"]},
                                                   "holds": started == "pressed" and run["state"] == "review" and run["stages"] == ["Read what goes with the task", "Note each part", "Put the notes in order"] and len(noting) >= 5
                                                   and len(run["read"]) == 1 and run["read"][0][1:] == ["whole", SAID, len(noting)] and "was read whole, in" in run["lead"] and run["words"] > 500
                                                   and about["skill"] == "lecture-notes" and about["goesWith"] == [["Lecture 9: Water supply networks", "file", str(file)]] and review["headings"] >= 5 and review["points"] > 20}

    # 9. Panopto no longer takes the sign-in: the list says so, the card says so, and signing in again needs nothing typed
    standin["good"].clear()
    standin["renewing"] = "revoked at Panopto"
    places._held.clear()  # as after an hour: the pass held in memory has run out
    mark, before = len(standin["asked"]), dict(keys.held)
    open_brief(window, skill=False)
    press(window, "#layer .brief .dropzone button", "From Panopto", 0.2)
    wait_for(window, "document.querySelector('#layer .brief .place-row p.bad') ? 'yes' : ''", 15)
    panel = note("the list when the sign-in has run out", got(window, PANEL))
    press(window, "#layer .brief .place-row button", "Cancel")
    press(window, "#layer .brief-foot button", "Cancel")
    go(window, "connections")
    card = note("the card when the sign-in has run out", panopto_card(window))
    picture(window, "9_needs_your_sign_in")
    count = len(opened)
    pressed = note("Sign in again", press(window, ".conn button", "Sign in again", 0.2))
    wait_for(window, f"({STATUS}) === 'Waiting for your sign-in' ? 'yes' : ''", 10)
    waiting = panopto_card(window)
    no_form = not got(window, FORM)
    came = browser(opened[-1]) if len(opened) > count else {"page": "no sign-in was opened", "ended at": ""}
    wait_for(window, f"({STATUS}) === 'Connected' ? 'yes' : ''", 15)
    time.sleep(0.5)
    after = note("the card, signed in again", panopto_card(window))
    time.sleep(0.8)
    check["9. signed in again"] = {"list": panel["bad"], "card": [card["status"], card["said"], card["buttons"]], "pressed": pressed, "while waiting": [waiting["status"], waiting["said"], waiting["buttons"]], "no form was opened": no_form,
                                   "browser": came, "after": [after["status"], after["buttons"]], "the renewing pass changed": keys.held.get("panopto:refresh") != before.get("panopto:refresh"), "on disk": on_disk(),
                                   "asked of the stand-in": asked_since(mark), "port 9127 is listened on": listening(panopto.PORT),
                                   "holds": panel["bad"] == [panopto.SIGN_IN_AGAIN] and card["status"] == "Needs your sign-in" and panopto.SIGN_IN_AGAIN in card["said"] and card["buttons"] == ["Sign in again", "Change", "Disconnect"]
                                   and pressed == "pressed" and waiting["status"] == "Waiting for your sign-in" and any("What is connected stays as it is until you have." in said for said in waiting["said"]) and no_form
                                   and noirs.CAME_BACK.format(name="Panopto") in came["page"] and after["status"] == "Connected" and after["buttons"] == ["Change", "Disconnect"]
                                   and keys.held.get("panopto:refresh") == standin["renewing"] and keys.held.get("panopto:secret") == SECRET and on_disk() == {} and not listening(panopto.PORT)
                                   and [(one["path"].rsplit("/", 1)[-1], one.get("grant", "")) for one in asked_since(mark)] == [("token", "refresh_token"), ("authorize", ""), ("token", "authorization_code")]}

    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["10. no error on the page, and no browser was opened"] = {"errors": report["errors on the page"], "addresses Noir would have opened": len(opened),
                                                                   "holds": report["errors on the page"] == [] and len(opened) == 3 and all(one.startswith(f"{BASE}/Panopto/oauth2/connect/authorize?") for one in opened)}
    time.sleep(1.2)  # the page saves a moment after a change
    (MADE / "keys.json").write_text(json.dumps(keys.held), encoding="utf-8")  # the play's own note of what its password store held: made-up values, outside Noir's folder


# ------------------------------------------------------------ the same folder, opened again


def again(window, places, keys, opened):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.2)

    # 1. opened again: connected, with no sign-in and nothing asked of Panopto
    go(window, "connections")
    card = note("the card, opened again", panopto_card(window))
    picture(window, "10_opened_again_connected")
    check["1. opened again"] = {"card": [card["status"], card["facts"], card["buttons"]], "asked of the stand-in": len(standin["asked"]), "addresses opened": len(opened), "port 9127 is listened on": listening(panopto.PORT),
                                "holds": card["status"] == "Connected" and card["buttons"] == ["Change", "Disconnect"] and not standin["asked"] and not opened and not listening(panopto.PORT)}

    # 2. the list again: the pass is renewed from the password store, with nobody signing in
    before = keys.held.get("panopto:refresh")
    open_brief(window, skill=False)
    press(window, "#layer .brief .dropzone button", "From Panopto", 0.2)
    wait_for(window, "document.querySelector('#layer .brief .place-item') ? 'yes' : ''", 15)
    panel = note("Panopto's list, opened again", got(window, PANEL))
    press(window, "#layer .brief .place-row button", "Cancel")
    press(window, "#layer .brief-foot button", "Cancel")
    check["2. the list, with the pass renewed"] = {"items": [item[0] for item in panel["items"]], "asked of the stand-in": list(standin["asked"]), "the renewing pass changed": keys.held.get("panopto:refresh") != before, "on disk": on_disk(),
                                                   "holds": len(panel["items"]) == 3 and [(one["path"].rsplit("/", 1)[-1], one.get("grant", ""), one.get("client", one.get("pass", ""))) for one in standin["asked"]]
                                                   == [("token", "refresh_token", "right"), ("viewed", "", "right")] and keys.held.get("panopto:refresh") == standin["renewing"] != before and on_disk() == {} and not opened}

    # 3. the task and its lecture are as they were
    task = js(window, NEWEST)
    about, run = got(window, TASK % q(task)), got(window, RUN % q(task))
    file = connections_path().parent / "fetched" / "panopto" / "Lecture 9 Water supply networks.srt"
    check["3. what was made is still here"] = {"task": about, "read": run["read"], "fetched": fetched(),
                                               "holds": about["goesWith"] == [["Lecture 9: Water supply networks", "file", str(file)]] and about["versions"][0]["state"] == "review" and run["read"][0][1] == "whole" and fetched() == [file.name]}

    # 4. disconnected: asked first, every secret forgotten, and what was fetched stays the user's
    go(window, "connections")
    note("Disconnect", press(window, ".conn button", "Disconnect"))
    asked = got(window, "(() => { const pane = document.querySelector('#layer .dialog'); return JSON.stringify(pane ? pane.innerText.replace(/\\n+/g, ' | ').trim() : null); })()")
    note("Disconnect, in the question", js(window, PRESS % (q("#layer .dialog-foot button"), q("Disconnect"))))
    wait_for(window, f"({STATUS}) === 'Not connected' ? 'yes' : ''", 10)
    card = panopto_card(window)
    open_brief(window, skill=False) if False else None
    space = js(window, "window.noir.starter.home().id")
    go(window, f"space/{space}")
    js(window, "document.querySelector('.askbar').click()")
    wait_for(window, "document.querySelector('#layer .brief .dropzone') ? 'yes' : ''", 10)
    time.sleep(1.0)
    adders = got(window, BRIEF)["adders"]
    press(window, "#layer .brief-foot button", "Cancel")
    check["4. disconnected"] = {"asked": asked, "card": [card["status"], card["buttons"]], "password store": sorted(keys.held), "file": kept(), "fetched": fetched(), "the Brief offers": adders,
                                "holds": "Disconnect Panopto?" in (asked or "") and card["status"] == "Not connected" and card["buttons"] == ["Connect Panopto"] and keys.held == {}
                                and kept() == {"version": 1, "connections": {}} and fetched() == [file.name] and "From Panopto" not in adders and on_disk() == {}}
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["5. no error on the page"] = {"errors": report["errors on the page"], "holds": report["errors on the page"] == []}


# ------------------------------------------------------------ the window

opened = []
keys = MemoryKeys()
if PART == "again":
    keys.held.update(json.loads((MADE / "keys.json").read_text(encoding="utf-8")))  # what the first window's password store held, as Windows' own would have kept it


class Played(workspace.Bridge):
    def open_link(self, link):  # written down, not opened: the play opens nothing in the browser
        opened.append(link)
        return True


places = Connections(keys=keys)
bridge = Played(SavedWorkspace(saved_path()), connections=places)
bridge._runtime = Runtime(bridge._tell)
# The same call the real window makes when it opens (workspace.main, held by tests/test_workspace_due.py): what changes with
# nobody asking, such as a sign-in coming back from the browser, is told to the page. The first play of 20 December left it
# out, and its card went on waiting after the browser had come back.
places.watch(bridge._told_places)


def play(window):
    try:
        (first if PART == "first" else again)(window, places, keys, opened)
        report["ran to its end"] = True
        report["every check holds"] = all(one.get("holds") for one in report["checks"].values())
        report["asked of the stand-in"] = standin["asked"]
        report["asked anywhere but the stand-in"] = "nothing: the only address given to Noir was the stand-in's, and Ollama's on this computer"
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        places.stop()
        window.destroy()


x, y, width, height = workspace.open_size(workspace._work_area())
window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                               min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
bridge._window = window
window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)
window.events.closed += closed.set
webview.start(play, window)
server.shutdown()
if not report.get("every check holds") and not report.get("error"):
    # The play closes its own window when it ends, so a window that closed says nothing: what matters is whether the play got to its end.
    report["error"] = "not every check held" if report.get("ran to its end") else "the window was closed before the play ended"
(MADE / f"real_window_{PART}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
