"""Tried before anything was designed (24 December 2026): does opening a course's recordings line, from a browser with no
window that is signed in to the course site alone, sign it in to the recordings site and say which folder is the course's?

A throwaway Chrome and Edge, each with an empty profile in a temporary folder, reaching only the made-up school of
`school.js` on this computer. Nothing of the user's is touched and no window opens. It shows what a browser does, never
how a real Canvas or a real Panopto answers.

    python evals/school/lectures/probe.py      # writes probe.json beside it
"""

import json
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from concierge.browser import own  # noqa: E402


class School:
    def __init__(self):
        self.proc = subprocess.Popen(["node", str(HERE / "school.js")], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.told = json.loads(self.proc.stdout.readline())
        rules = ", ".join([f"MAP {name} 127.0.0.1:{self.told['port']}" for name in self.told["names"].values()] + ["MAP * ~NOTFOUND", "EXCLUDE 127.0.0.1"])
        self.switches = (f"--ignore-certificate-errors-spki-list={self.told['pin']}", f"--host-resolver-rules={rules}")

    def ask(self, path):
        context = ssl.create_default_context()
        context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
        return json.loads(urllib.request.urlopen(f"https://127.0.0.1:{self.told['port']}{path}", context=context, timeout=5).read())

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(5)


class Browser:
    def __init__(self, exe, profile, switches):
        self.pipe = own.Pipe(exe, profile, switches)

    def open(self, address):
        target = self.pipe.send("Target.createTarget", {"url": address})["targetId"]
        return self.pipe.send("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]

    def frames(self, tab):
        def flat(node):
            yield node["frame"].get("url", "") + node["frame"].get("urlFragment", "")
            for child in node.get("childFrames", []):
                yield from flat(child)
        return list(flat(self.pipe.send("Page.getFrameTree", {}, tab)["frameTree"]))

    def until(self, tab, wanted, seconds=8):
        """The tab's frames once one of them is at `wanted`, or as they stand when the time is up."""
        end = time.monotonic() + seconds
        while True:
            try:
                now = self.frames(tab)
            except own.Trouble:
                now = []
            if any(wanted in one for one in now) or time.monotonic() > end:
                return now
            time.sleep(0.1)

    def run(self, tab, script):
        said = self.pipe.send("Runtime.evaluate", {"expression": script, "awaitPromise": True, "returnByValue": True}, tab)
        return said.get("result", {}).get("value")

    def close(self):
        self.pipe.close()


LIST = """fetch("/Panopto/Services/Data.svc/GetSessions", {method: "POST", credentials: "include", redirect: "manual", headers: {"Content-Type": "application/json"},
  body: JSON.stringify({queryParameters: {folderID: %s, sortColumn: 1, sortAscending: false, maxResults: 50, page: 0, getFolderData: true}})}).then((a) => a.json()).then((a) => a.d.Results.map((one) => one.SessionName))"""
CAPTIONS = """fetch("/Panopto/Pages/Transcription/GenerateSRT.ashx?id=%s", {credentials: "include", redirect: "manual"}).then(async (a) => [a.status, a.type, (await a.text()).slice(0, 80)])"""


def play(name, exe):
    school, folder = School(), Path(tempfile.mkdtemp(prefix="noir-lectures-probe-"))
    told, found = school.told, {}
    line = f"{told['canvas']}/courses/1/external_tools/594"
    try:
        # 1. Not signed in to the course site: the line leads to its sign-in, never to the recordings.
        browser = Browser(exe, folder / "a", school.switches)
        tab = browser.open(line + "?display=borderless")
        found["signed out, the line leads to"] = browser.until(tab, "/login")[0].replace(told["canvas"], "canvas")
        # 2. Signed in to the course site alone.
        browser.until(browser.open(f"{told['canvas']}/__sign_in"), "__sign_in")
        time.sleep(0.5)
        school.ask("/__forget")
        began = time.monotonic()
        tab = browser.open(line + "?display=borderless")
        at = browser.until(tab, "folderID")
        found["whole page: it ends at"] = at[0].replace(told["panopto"], "panopto")
        found["whole page: seconds"] = round(time.monotonic() - began, 2)
        found["whole page: the folder is told"] = told["folder"] in at[0]
        found["whole page: what was asked"] = [f"{one['site']} {one['method']} {one['path']}" for one in school.ask("/__asked")]
        time.sleep(0.3)
        found["its lectures, asked from there"] = browser.run(tab, LIST % json.dumps(told["folder"]))
        found["a lecture's captions, asked from there"] = browser.run(tab, CAPTIONS % told["lecture"])
        browser.close()
        # 3. The same through the course site's ordinary page, where the recordings sit in a frame.
        browser = Browser(exe, folder / "b", school.switches)
        browser.until(browser.open(f"{told['canvas']}/__sign_in"), "__sign_in")
        time.sleep(0.5)
        at = browser.until(browser.open(line), "folderID")
        found["in a frame: a frame ends at the folder"] = any(told["folder"] in one for one in at)
        tab = browser.open(f"{told['panopto']}/Panopto/Pages/Sessions/List.aspx")
        browser.until(tab, "List.aspx")
        time.sleep(0.3)
        found["in a frame: signed in to the recordings site afterwards"] = browser.run(tab, "document.body.innerText")
        # 4. Nobody signed in to the recordings site: what its list and its captions say.
        browser.close()
        browser = Browser(exe, folder / "c", school.switches)
        tab = browser.open(f"{told['panopto']}/Panopto/Pages/Sessions/List.aspx")
        browser.until(tab, "List.aspx")
        time.sleep(0.3)
        found["signed out there: its lectures"] = browser.run(tab, LIST % json.dumps(told["folder"]))
        found["signed out there: captions"] = browser.run(tab, CAPTIONS % told["lecture"])
        browser.close()
    finally:
        school.close()
        shutil.rmtree(folder, ignore_errors=True)
    return found


if __name__ == "__main__":
    browsers = own._installed()
    with ThreadPoolExecutor(len(browsers)) as pool:
        told = dict(zip([name for name, _ in browsers], pool.map(lambda one: play(*one), browsers)))
    (HERE / "probe.json").write_text(json.dumps(told, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(told, indent=1, ensure_ascii=False))
