"""A probe, not part of the app (23 December 2026). The one way it was kept: 'continue where you left off' set on the browser's own settings page, through the pipe, before the sign-in. Then an ordinary window signs in, is closed as a person closes it, and two later starts with no window are still signed in. Run with chrome or edge.
Throwaway profiles in a temporary folder, against the made-up school of ../school.js on this computer. Nothing of the user's own browser is touched.
It reads a throwaway profile's own cookie file where it says so: only a probe does that, never the app."""
import json, msvcrt, os, shutil, subprocess, sys, tempfile, time, threading, base64
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
EXES = {"chrome": [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"],
        "edge": [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]}


class Piped:
    def __init__(self, exe, profile, extra, headless=True):
        r_cmd, w_cmd = os.pipe()
        r_out, w_out = os.pipe()
        h_in, h_out = msvcrt.get_osfhandle(r_cmd), msvcrt.get_osfhandle(w_out)
        os.set_handle_inheritable(h_in, True)
        os.set_handle_inheritable(h_out, True)
        si = subprocess.STARTUPINFO()
        si.lpAttributeList = {"handle_list": [h_in, h_out]}
        args = [exe, f"--user-data-dir={profile}", "--remote-debugging-pipe", f"--remote-debugging-io-pipes={h_in},{h_out}", "--no-first-run", "--no-default-browser-check",
                "--disable-background-mode", "--disable-sync", "--disable-component-update", "--disable-background-networking", *(["--headless=new"] if headless else []), *extra, "about:blank"]
        self.proc = subprocess.Popen(args, startupinfo=si, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(r_cmd), os.close(w_out)
        self.out, self.inp = os.fdopen(w_cmd, "wb", buffering=0), os.fdopen(r_out, "rb", buffering=0)
        self.next, self.buf, self.got, self.events = 1, b"", {}, []

    def _read(self, want, seconds=20):
        end = time.time() + seconds
        while want not in self.got:
            if time.time() > end:
                raise TimeoutError("no answer")
            chunk = self.inp.read(65536)
            if not chunk:
                raise EOFError("the browser closed the pipe")
            self.buf += chunk
            while b"\0" in self.buf:
                one, self.buf = self.buf.split(b"\0", 1)
                msg = json.loads(one)
                if "id" in msg:
                    self.got[msg["id"]] = msg
                else:
                    self.events.append(msg)
        return self.got.pop(want)

    def send(self, method, params=None, session=None, seconds=20):
        ident, self.next = self.next, self.next + 1
        msg = {"id": ident, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.out.write(json.dumps(msg).encode() + b"\0")
        back = self._read(ident, seconds)
        if "error" in back:
            raise RuntimeError(f"{method}: {back['error']}")
        return back["result"]

    def close(self):
        try:
            self.send("Browser.close", seconds=5)
        except Exception:
            pass
        try:
            self.proc.wait(10)
        except Exception:
            self.proc.kill()


def tab(b, url):
    target = b.send("Target.createTarget", {"url": url})["targetId"]
    session = b.send("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
    time.sleep(1.5)
    return target, session


def evaluate(b, session, code):
    got = b.send("Runtime.evaluate", {"expression": code, "awaitPromise": True, "returnByValue": True}, session)
    return got["result"].get("value"), got.get("exceptionDetails")


ASK = """(async (path) => { try { const r = await fetch(path, { method: "GET", credentials: "include", redirect: "manual", cache: "no-store", headers: { Accept: "application/json+canvas-string-ids, application/json" } });
  const text = await r.text(); return JSON.stringify({ status: r.status, type: r.type, link: r.headers.get("Link") || "", text: text.slice(0, 300) }); } catch (e) { return JSON.stringify({ error: String(e) }); } })(%s)"""


import ctypes, ssl, urllib.request
from ctypes import wintypes

def asked_of(told, forget=False):
    """What the made-up school was asked, from the school itself (its own address on this computer)."""
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(f"https://127.0.0.1:{told['port']}/" + ("__forget" if forget else "__asked"), headers={"Host": told["names"]["canvas"]})
    return [f"{one['site']} {one['path']}" for one in json.loads(urllib.request.urlopen(req, context=ctx, timeout=5).read())]

def close_windows(pid):
    """Close a browser's windows the way a person does: the close message, to each window of that process."""
    user = ctypes.windll.user32
    found = []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True
    user.EnumWindows(each, 0)
    for hwnd in found:
        user.PostMessageW(hwnd, 0x0010, 0, 0)
    return len(found)


import sqlite3, glob
def rows(profile):
    """What a throwaway profile's own cookie file holds of the made-up sign-in: probe only, never the app."""
    found = []
    for path in glob.glob(str(Path(profile) / "Default" / "**" / "Cookies"), recursive=True):
        try:
            db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            found += [dict(zip(("name", "has_expires", "is_persistent"), row)) for row in db.execute("select name, has_expires, is_persistent from cookies")]
            db.close()
        except Exception as error:
            found.append(repr(error)[:120])
    return found

school = subprocess.Popen(["node", str(REPO / "evals/school/own-browser/school.js")], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
told = json.loads(school.stdout.readline())
rules = ", ".join([f"MAP {name} 127.0.0.1:{told['port']}" for name in told["names"].values()] + ["MAP * ~NOTFOUND", "EXCLUDE 127.0.0.1"])
extra = [f"--ignore-certificate-errors-spki-list={told['pin']}", f"--host-resolver-rules={rules}"]
site = told["site"]
exe = next(p for p in EXES["chrome"] if os.path.isfile(p))
OFF = ["--window-position=-3000,-3000", "--window-size=600,400"]

WHICH = sys.argv[1] if len(sys.argv) > 1 else "chrome"
exe = next(p for p in EXES[WHICH] if os.path.isfile(p))
SETTINGS = {"chrome": "chrome://settings/onStartup", "edge": "edge://settings/startHomeNTP"}[WHICH]
SET = """new Promise((done) => { try { chrome.settingsPrivate.setPref("session.restore_on_startup", 1, "", (ok) => chrome.settingsPrivate.getPref("session.restore_on_startup", (now) => done(JSON.stringify({ ok, now: now && now.value })))); } catch (e) { done("refused: " + e); } })"""
profile = tempfile.mkdtemp(prefix="noir-probe-set-")
try:
    # The browser's own setting "continue where you left off", set on its own settings page of this throwaway profile.
    b = Piped(exe, profile, extra)
    _, s = tab(b, SETTINGS)
    time.sleep(1.5)
    print("set on its settings page:", evaluate(b, s, SET))
    b.close(); time.sleep(1.5)
    for turn in range(2):
        plain = subprocess.Popen([exe, f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check", "--disable-background-mode", *OFF, *extra, "--new-window", site + f"/__sign_in/set{turn}x{os.getpid()}"],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(9); close_windows(plain.pid); plain.wait(20); time.sleep(1.5)
        print(f"sign-in window {turn}: written down when it closed:", rows(profile))
        stands = []
        for _ in range(2):
            shutil.rmtree(Path(profile) / "Default" / "Sessions", ignore_errors=True)
            b = Piped(exe, profile, extra)
            _, s = tab(b, site + "/api/v1/users/self")
            stands.append(json.loads(evaluate(b, s, ASK % json.dumps("/api/v1/users/self"))[0]).get("status"))
            pages = len(b.send("Target.getTargets")["targetInfos"])
            b.close(); time.sleep(1.5)
        print(f"  signed in at two later starts with no window and no switch: {stands}; pages open: {pages}; written down after them: {rows(profile)}")
        if turn == 0:  # signed out at the school, as when a sign-in runs out: the next window signs in afresh
            b = Piped(exe, profile, extra); tab(b, site + "/__sign_out"); b.close(); time.sleep(1.5)
finally:
    school.stdin.close(); school.wait(5)
    time.sleep(0.8); shutil.rmtree(profile, ignore_errors=True)
