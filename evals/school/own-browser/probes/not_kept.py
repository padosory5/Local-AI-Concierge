"""A probe, not part of the app (23 December 2026). Six ways a sign-in with no date on it was NOT kept once the sign-in window closed: nothing set, a start-up setting written by hand into the profile, a start-up switch on the sign-in window or on the later start, background mode left alone, the profile started once before. A dated sign-in is the control, and is kept.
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

import threading
CASES = {
    "1 dated, nothing written first": ("__sign_in_dated", None, []),
    "2 no date, nothing written first": ("__sign_in", None, []),
    "3 no date, the startup pref written first": ("__sign_in", {"session": {"restore_on_startup": 1}}, []),
    "4 no date, the sign-in window itself started with the switch": ("__sign_in", None, ["--restore-last-session"]),
    "5 no date, the pref written first, background mode left alone": ("__sign_in", {"session": {"restore_on_startup": 1}}, ["KEEP_BACKGROUND"]),
    "6 no date, the profile started once before, then the switch on the sign-in window": ("__sign_in", "TWICE", ["--restore-last-session"]),
}
out, lock = {}, threading.Lock()
def one(label, kind, pref, more, n):
    profile = tempfile.mkdtemp(prefix="noir-probe-db-")
    try:
        base = [exe, f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check", *([] if "KEEP_BACKGROUND" in more else ["--disable-background-mode"]), *OFF, *extra]
        more = [m for m in more if m != "KEEP_BACKGROUND"]
        if isinstance(pref, dict):
            (Path(profile) / "Default").mkdir(parents=True)
            (Path(profile) / "Default" / "Preferences").write_text(json.dumps(pref), encoding="utf-8")
        if pref == "TWICE":  # the profile is made by a first start that goes nowhere, so the sign-in window's start is not its first
            first = subprocess.Popen([*base, "--new-window", "about:blank"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(6); close_windows(first.pid); first.wait(20); time.sleep(1.5)
        plain = subprocess.Popen([*base, *more, "--new-window", site + f"/{kind}/db{n}x{os.getpid()}"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(9)
        close_windows(plain.pid)
        plain.wait(20)
        time.sleep(1.5)
        after = rows(profile)
        # and does it come back: a later start with no window, with the switch, tabs forgotten first
        shutil.rmtree(Path(profile) / "Default" / "Sessions", ignore_errors=True)
        b = Piped(exe, profile, extra + ["--restore-last-session"])
        _, s = tab(b, site + "/api/v1/users/self")
        status = json.loads(evaluate(b, s, ASK % json.dumps("/api/v1/users/self"))[0]).get("status")
        b.close()
        with lock:
            out[label] = {"written down when the window closed": after, "signed in at a later start with no window": status}
    except Exception as error:
        with lock:
            out[label] = repr(error)[:300]
    finally:
        time.sleep(0.8); shutil.rmtree(profile, ignore_errors=True)
try:
    threads = [threading.Thread(target=one, args=(label, *case, n)) for n, (label, case) in enumerate(CASES.items())]
    for t in threads:
        t.start(); time.sleep(1.5)
    for t in threads:
        t.join()
finally:
    school.stdin.close(); school.wait(5)
for label in sorted(out):
    print(label, "|", out[label])
