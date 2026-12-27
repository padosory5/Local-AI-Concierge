"""A probe, not part of the app (23 December 2026). Whether Python on Windows can drive a browser by its debugging pipe, what that browser says of itself, whether a list can be asked from a page of the site, and whether a file can be loaded across the site's redirect to its file store.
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

school = subprocess.Popen(["node", str(REPO / "evals/school/own-browser/school.js")], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
told = json.loads(school.stdout.readline())
rules = ", ".join([f"MAP {name} 127.0.0.1:{told['port']}" for name in told["names"].values()] + ["MAP * ~NOTFOUND", "EXCLUDE 127.0.0.1"])
extra = [f"--ignore-certificate-errors-spki-list={told['pin']}", f"--host-resolver-rules={rules}"]
site = told["site"]
report = {}
try:
    for name, paths in EXES.items():
        exe = next((p for p in paths if os.path.isfile(p)), None)
        if not exe:
            report[name] = "not installed"
            continue
        mine = report[name] = {}
        for restore in (False, True):
            profile = tempfile.mkdtemp(prefix=f"noir-probe-{name}-")
            if restore:  # "continue where you left off": the pref that keeps session cookies over a restart
                (Path(profile) / "Default").mkdir(parents=True)
                (Path(profile) / "Default" / "Preferences").write_text(json.dumps({"session": {"restore_on_startup": 1}}), encoding="utf-8")
            key = f"restore={restore}"
            try:
                b = Piped(exe, profile, extra)
                mine.setdefault("version", b.send("Browser.getVersion")["product"])
                _, s = tab(b, site + "/")  # the made-up front page sets the session cookie
                mine.setdefault("webdriver under the pipe, headless", evaluate(b, s, "navigator.webdriver")[0])
                mine.setdefault("user agent", evaluate(b, s, "navigator.userAgent")[0])
                first = json.loads(evaluate(b, s, ASK % json.dumps("/api/v1/users/self"))[0])
                mine[f"{key}: signed in after the front page"] = first.get("status")
                if not restore:
                    # A JSON address as the page: is fetch from it same-origin, with the cookie?
                    _, j = tab(b, site + "/api/v1/users/self")
                    again = json.loads(evaluate(b, j, ASK % json.dumps("/api/v1/courses?enrollment_state=active"))[0])
                    mine["a list address as the page, then a fetch from it"] = [again.get("status"), again.get("text", "")[:40]]
                    # A file: the site's own download address, which sends the browser on to another name.
                    frame = b.send("Page.getFrameTree", {}, s)["frameTree"]["frame"]["id"]
                    try:
                        got = b.send("Network.loadNetworkResource", {"frameId": frame, "url": site + "/files/5/download", "options": {"disableCache": True, "includeCredentials": True}}, s)["resource"]
                        body = b""
                        if got.get("stream"):
                            while True:
                                part = b.send("IO.read", {"handle": got["stream"]}, s)
                                body += base64.b64decode(part["data"]) if part.get("base64Encoded") else part["data"].encode()
                                if part.get("eof"):
                                    break
                            b.send("IO.close", {"handle": got["stream"]}, s)
                        mine["a file through loadNetworkResource"] = {"success": got.get("success"), "status": got.get("httpStatusCode"), "bytes": len(body), "right": body.decode("utf-8", "replace") == told["handout"]}
                    except Exception as error:
                        mine["a file through loadNetworkResource"] = repr(error)[:300]
                    cross = evaluate(b, s, """(async () => { try { const r = await fetch("/files/5/download", { credentials: "include" }); return "page fetch: " + r.status + " " + (await r.text()).length; } catch (e) { return "page fetch refused: " + e; } })()""")[0]
                    mine["the same file by the page's own fetch"] = cross
                b.close()
                time.sleep(1.0)
                b = Piped(exe, profile, extra)
                _, s = tab(b, site + "/api/v1/users/self")
                after = json.loads(evaluate(b, s, ASK % json.dumps("/api/v1/users/self"))[0])
                mine[f"{key}: signed in after the browser was closed and started again"] = after.get("status")
                b.close()
            except Exception as error:
                mine[f"{key}: error"] = repr(error)[:400]
            finally:
                time.sleep(0.5)
                shutil.rmtree(profile, ignore_errors=True)
finally:
    school.stdin.close()
    school.wait(5)
print(json.dumps(report, indent=1))
