"""Faults planted one at a time in the Panopto connection's code, each of which the tests must catch (20 December 2026).

The repository's code and tests are copied to a temporary folder, and the faults are planted
in the copy: the working files are never touched. For each fault the tests of the connections
and of the window's pages are run in the copy, and the file is put back as it was. A fault
no test fails on is a gap. What the first play found is in CLAUDE.md, with the count.
Run from the repository's root:

    python evals/school/panopto/planted_faults.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
P, C, B, W = "concierge/connections/panopto.py", "concierge/connections/__init__.py", "concierge/ui/workspace/__init__.py", "concierge/ui/workspace/web/"
TESTS = ["tests/test_panopto.py", "tests/test_workspace_panopto.py", "tests/test_connections.py", "tests/test_workspace_due.py", "tests/test_workspace.py",
         "tests/test_workspace_brief.py", "tests/test_workspace_keep.py", "tests/test_workspace_models.py"]
FAULTS = [
    # Panopto's own code: the address, the sign-in, the passes
    ("an address without https is taken", P, '    if parts.scheme.lower() != "https" and name != LOOPBACK:\n        raise ConnectionProblem(NOT_SECURE)', "    pass"),
    ("an address with a name and password in it is taken", P, 'or parts.username or parts.password or "." not in name', 'or "." not in name'),
    ("a link for another site is asked for at the user's own", P, "    if there != _host(base):\n        raise ConnectionProblem(ANOTHER_SITE.format(there=there, host=_host(base)))\n", ""),
    ("the secret is in the sign-in's address", P, '"scope": SCOPE, "state": state}', '"scope": SCOPE, "state": state, "client_secret": secret}'),
    ("the sign-in's address carries no state", P, '"scope": SCOPE, "state": state}', '"scope": SCOPE}'),
    ("the pass that renews is not asked for", P, 'SCOPE = "openid api offline_access"', 'SCOPE = "openid api"'),
    ("the code is exchanged without the secret", P, 'data=dict(asked, client_id=values.get("client", ""), client_secret=values.get("secret", ""))', 'data=dict(asked, client_id=values.get("client", ""))'),
    ("a wrong client is said to be a sign-in that waited too long", P, 'if said in ("invalid_client", "unauthorized_client") or reply.status_code == 401:', "if False:"),
    ("a reply with no pass in it is taken", P, 'if not isinstance(told, dict) or not isinstance(told.get("access_token"), str) or not told["access_token"]:', "if not isinstance(told, dict):"),
    ("the hour's pass is used after it ran out", P, 'held["until"] > reach.now + timedelta(seconds=EARLY):', 'held["until"] > reach.now - timedelta(days=1):'),
    ("the pass is renewed at every question", P, 'if not fresh and held.get("token")', 'if False and held.get("token")'),
    ("a new renewing pass is not kept", P, '        reach.keep("refresh", new)\n', ""),
    ("a renewal Panopto refuses is not a sign-in that ran out", P, 'SignedOut(SIGN_IN_AGAIN))\n    if new and new != renews:', 'ConnectionProblem(SIGN_IN_AGAIN))\n    if new and new != renews:'),
    ("a pass Panopto forgot early is not renewed", P, "    for attempt in (0, 1):", "    for attempt in (0,):"),
    ("being refused one thing is said as the sign-in running out", P, "    if reply.status_code == 403:\n        raise ConnectionProblem(refused)", "    if reply.status_code == 403:\n        raise SignedOut(refused)"),
    # Panopto's own code: the list and the captions
    ("more lectures are listed than fit to pick from", P, 'GUID.fullmatch(str(row.get("Id") or ""))][:LISTED]', 'GUID.fullmatch(str(row.get("Id") or ""))]'),
    ("a row that is no lecture is listed", P, 'if isinstance(row, dict) and GUID.fullmatch(str(row.get("Id") or ""))]', "if isinstance(row, dict)]"),
    ("the list is asked for oldest first", P, '"sortOrder": "Desc"', '"sortOrder": "Asc"'),
    ("a web page is kept as captions", P, 'if not text.strip() or start.startswith(("<!doctype", "<html", "<head", "<?xml", "{")):', "if not text.strip():"),
    ("the pass is sent to another site for the captions", P,
     '    if not _there(base, link):  # the pass goes nowhere but the address the user gave\n        raise ConnectionProblem(CAPTIONS_REFUSED.format(name=one["name"]))\n', ""),
    ("a download is followed to another site", P, '        if not _there(base, to):\n            return ""\n', ""),
    ("a host that only begins like the user's is taken for it", P, 'return url[:len(base) + 1].lower() == f"{base}/"', "return url.lower().startswith(base)"),
    ("a download is followed without end", P, "    for _ in range(HOPS + 1):", "    for _ in range(50):"),
    ("the cookie is asked for when the pass was enough", P, "    if not ext:\n        entered = _ask(", "    if True:\n        entered = _ask("),
    ("the pass goes along with the cookie", P, "text = _download(reach, link, {}, cookies)", "text = _download(reach, link, bearer, cookies)"),
    ("a lecture with no captions is not said to have none", P, '    if not link:\n        raise ConnectionProblem(NO_CAPTIONS.format(name=one["name"]))\n', ""),
    ("the words are counted with the captions' times", P, 'count = len((captions_text(text) if ext != ".txt" else text).split())', "count = len(text.split())"),
    ("captions with times are kept as plain text", P, 'ext = ".vtt" if text.lstrip().upper().startswith("WEBVTT") else ".srt" if timed else ".txt"', 'ext = ".txt"'),
    ("a download is not read from its bytes", P, "    if isinstance(raw, (bytes, bytearray)):", "    if False:"),
    ("Panopto is declared as read on a timer", P, 'due=False, signs_in=True, holds=("refresh",),', 'due=True, signs_in=True, holds=("refresh",),'),
    ("the pass that renews is not the declaration's to keep", P, 'due=False, signs_in=True, holds=("refresh",),', "due=False, signs_in=True, holds=(),"),
    ("the values to type at Panopto are not declared", P, 'copy=(("Client type", "Server-side Web Application"), ("Redirect URL", f"http://localhost:{PORT}{PATH}"), ("CORS Origin URL", CORS))),', "),"),
    # Noir's connections: the wait for the browser
    ("the answer is taken whatever state it brings", C,
     'not signing.get("answered")\n                        and hmac.compare_digest(str(query.get("state") or "").encode(), signing["state"].encode()))', 'not signing.get("answered"))'),
    ("one sign-in's answer can be taken twice", C, '                signing["answered"] = True  # one answer to one sign-in\n', "                pass\n"),
    ("a sign-in that was declined is exchanged anyway", C, '        if query.get("error") or not code:', "        if not code:"),
    ("the browser's page says why a sign-in failed", C, "self._fail(key, signing, DECLINED.format(name=place.name))\n            return CAME_BACK_BADLY, True",
     "self._fail(key, signing, DECLINED.format(name=place.name))\n            return DECLINED.format(name=place.name), True"),
    ("what the browser brought is written into its page", C, "body = PAGE.format(words=html.escape(words)).encode", "body = PAGE.format(words=html.escape(words) + asked.query).encode"),
    ("any address on the port is answered", C, "                if asked.path != wait._path:\n                    self.send_error(404)\n                    return\n", ""),
    ("an arrival is written down", C, "            def log_message(self, *told):\n                pass  # the address asked for holds the sign-in's code: nothing of it is printed or kept\n", ""),
    ("the wait listens on every address of the computer", C, '_OnThisComputer(("127.0.0.1", self.port), self._handler())', '_OnThisComputer(("0.0.0.0", self.port), self._handler())'),
    ("the port may be shared with another program", C, "    allow_reuse_address = False\n", "    allow_reuse_address = True\n"),
    ("the wait never ends by itself", C, "        self._timer.daemon = True\n        self._timer.start()\n", "        self._timer.daemon = True\n"),
    ("nobody coming back leaves the port open", C, '            self._fail(key, signing, NOBODY_CAME.format(name=CATALOG[key].name))\n            signing["wait"].close()',
     "            self._fail(key, signing, NOBODY_CAME.format(name=CATALOG[key].name))"),
    ("giving up leaves the port open", C, '        if signing and signing.get("wait"):\n            signing["wait"].close()', "        pass"),
    ("a sign-in begun the moment one ended is told the port is busy", C,
     "            if not ending:\n                raise\n            for one in ending:\n                one.over.wait(LET_GO_SECONDS)\n            wait.start()", "            raise"),
    ("a port another program has is not said", C, '            return {"ok": False, "why": PORT_BUSY.format(name=place.name, port=begun["port"])}', '            return {"ok": True, "waiting": True, "open": begun["open"], "listing": self.listing()}'),
    # Noir's connections: what is kept, and when
    ("what was connected is forgotten when a new sign-in starts", C, '        self._end_wait(place.key)\n        signing = {"way": way.key',
     '        self._end_wait(place.key)\n        self._state.pop(place.key, None)\n        signing = {"way": way.key'),
    ("the secret is kept while the browser is waited for", C, '        self._end_wait(place.key)\n        signing = {"way": way.key',
     '        self._end_wait(place.key)\n        self._keys.set(f"{place.key}:secret", given["secret"])\n        signing = {"way": way.key'),
    ("the typed secret is written to the file", C,
     '"values": {s.slot: signing["values"][s.slot] for s in way.settings if s.kind != SECRET},', '"values": dict(signing["values"]),'),
    ("the pass that renews is not put in the password store", C, '                    if (done.get("secrets") or {}).get(slot):\n                        self._keys.set(f"{key}:{slot}", done["secrets"][slot])', "                    pass"),
    ("a password store that refuses still connects", C, "                self._signing[key] = {\"way\": signing[\"way\"], \"failed\": True, \"why\": NO_STORE}\n                stored = False", "                stored = True"),
    ("the window is not told when the browser has come back", C, "        self._say()\n        return (CAME_BACK.format(name=place.name) if stored else CAME_BACK_BADLY), True",
     "        return (CAME_BACK.format(name=place.name) if stored else CAME_BACK_BADLY), True"),
    ("the window is not told why a sign-in came to nothing", C, '"failed": True, "why": why}\n        self._say()', '"failed": True, "why": why}'),
    ("a page is told the sign-in's address", C, '"why": signing.get("why", "")} if signing else None},', '"why": signing.get("why", ""), "open": signing.get("open", "")} if signing else None},'),
    ("a place with no dates is a source of what is due", C, 'for one in told if one["state"]["connected"] and one["state"]["due"]]', 'for one in told if one["state"]["connected"]]'),
    ("a place not connected is said to hand tasks something", C, '"gives": bool(one and gives and place.fetch),', '"gives": bool(gives and place.fetch),'),
    ("a page is not told what to make at the place", C, '"before": s.before, "copy": [list(pair) for pair in s.copy]}', '"before": "", "copy": []}'),
    ("disconnecting leaves the pass that renews in the password store", C, "if setting.kind == SECRET] + list(each.holds):\n                try:\n                    self._keys.forget",
     "if setting.kind == SECRET]:\n                try:\n                    self._keys.forget"),
    ("disconnecting leaves the hour's pass in memory", C, "                self._held.pop(place.key, None)\n", ""),
    ("a sign-in is opened again with the secret gone", C,
     '        if any(not given.get(setting.slot) for setting in way.settings):\n            return {"ok": False, "why": SECRET_GONE.format(name=place.name)}\n        return self._begin(place, way, given)',
     "        return self._begin(place, way, given)"),
    ("a practice run listens for a browser", C, "        if self.practice:  # no browser and no listening: the made-up place says yes at once", "        if False:"),
    # Noir's connections: what a place hands a task
    ("one question's own trouble is put on the card", C, 'stands = problem if out else "" if not problem else None', "stands = problem"),
    ("a place that answers again stays marked", C, 'stands = problem if out else "" if not problem else None', "stands = problem if out else None"),
    ("the sign-in running out is told at every question", C, 'now.get("since") == one.get("since") and now.get("error", "") != stands:', 'now.get("since") == one.get("since"):'),
    ("two questions go to the place at once", C, "        with self._asking:\n            try:\n                answer = ask(", "        if True:\n            try:\n                answer = ask("),
    ("captions that changed are written over the first file", C, "            if not target.exists():\n                break\n            if target.is_file()", "            if True:\n                break\n            if target.is_file()"),
    ("the same captions fetched again make a second file", C, "            if target.is_file() and target.read_bytes() == raw:\n                return target\n", ""),
    ("a practice run hands back the captions with their times", C, 'text=captions_text(got["text"]) if got["ext"] in CAPTIONS else got["text"])', 'text=got["text"])'),
    ("a disk that refuses is not said", C, '            except OSError:\n                return {"ok": False, "why": NOT_KEPT.format(name=place.name)}', '            except OSError:\n                return dict(told, kind="file", path="")'),
    ("a secret a place changed is used only if the password store took it", C, '            held.setdefault("kept", {})[slot] = value\n', ""),
    # the window's side
    ("the sign-in's address is handed to the page", B, 'address = done.pop("open", "") if isinstance(done, dict) else ""', 'address = done.get("open", "") if isinstance(done, dict) else ""'),
    ("the browser is said to have opened without being asked", B, '            done["opened"] = self.open_link(address)', '            done["opened"] = True'),
    # the Connections page
    ("the secret's box shows what is typed", W + "connections.js", 'if (secret) { node.type = "password"; node.autocomplete = "off"; }', "if (false) { }"),
    ("what to make at the place is not on the form", W + "connections.js", "return [first, field(setting.label, node, setting.where)].filter(Boolean);", "return [field(setting.label, node, setting.where)];"),
    ("a sign-in's button says Connect", W + "connections.js", 'const go = (chosen) => (chosen.signs_in ? `Sign in to ${one.name}` : "Connect");', 'const go = (chosen) => "Connect";'),
    ("the form says connected when the sign-in only opened", W + "connections.js", "          else toast(`${one.name} is connected: ${done.found}.`);", "          toast(`${one.name} is connected: ${done.found}.`);"),
    ("a browser that didn't open is not said", W + "connections.js", "          if (done.waiting) toast(done.opened === false ? ", "          if (done.waiting) toast(false ? "),
    ("the waiting card offers a second sign-in", W + "connections.js", '        waits ? null : el("div", "settings-actions", button("btn primary", `Connect ${one.name}`', '        el("div", "settings-actions", button("btn primary", `Connect ${one.name}`'),
    ("connected is said at every listing", W + "connections.js", "if (waited.has(one.key) && one.state.connected && !one.state.signing && !one.state.error) toast(", "if (one.state.connected && !one.state.signing && !one.state.error) toast("),
    ("a sign-in that came to nothing is said to be connected", W + "connections.js", "if (waited.has(one.key) && one.state.connected && !one.state.signing && !one.state.error) toast(", "if (waited.has(one.key)) toast("),
    ("a place with no dates is offered Read again", W + "connections.js", 'el("div", "settings-actions", state.due ? again : null,', 'el("div", "settings-actions", again,'),
    ("a sign-in that ran out is not offered again on the card", W + "connections.js", 'out && !waits ? button("btn primary", "Sign in again", () => signIn(one)) : null,', "null,"),
    ("why a sign-in came to nothing is not on the card", W + "connections.js", 'if (!state.waiting) return [el("p", "part-quiet bad", state.why || "That sign-in didn\'t work.")];', "if (!state.waiting) return [];"),
    ("Stop waiting stops nothing", W + "connections.js", 'button("btn", "Stop waiting", async () => take(await api().stop_connecting(one.key)))', 'button("btn", "Stop waiting", async () => {})'),
    ("a waiting sign-in at a connected place says nothing is kept", W + "connections.js", 'one.state.connected ? "What is connected stays as it is until you have." : "Nothing is kept until you have."', '"Nothing is kept until you have."'),
    ("a place with no dates is read behind the page", W + "connections.js", "    if (told && told.due.sources.length) check();", "    if (told) check();"),
    # the Brief
    ("a place's list is asked for when the Brief opens", W + "brief.js", "filter((one) => one.state && one.state.gives && one.gives);\n    draw();", "filter((one) => one.state && one.state.gives && one.gives);\n    givers.forEach((one) => api.material(one.key));\n    draw();"),
    ("a place that is not connected is offered", W + "brief.js", "filter((one) => one.state && one.state.gives && one.gives);", "filter((one) => one.gives);"),
    ("a second thing is fetched while one is on its way", W + "brief.js", "    if (!mine || mine.busy) return;", "    if (!mine) return;"),
    ("the list can be pressed while one is fetched", W + "brief.js", "      node.disabled = Boolean(from.busy);", "      node.disabled = false;"),
    ("a refusal puts the list away", W + "brief.js", 'if (!got || !got.ok) { mine.why = (got && got.why) || "That didn\'t work."; return draw(); }', "if (!got || !got.ok) { at.from = null; return draw(); }"),
    ("a pasted link goes over with its spaces", W + "brief.js", 'const asked = String(what || "").trim();', 'const asked = String(what || "");'),
    ("Enter with Ctrl in the link's box adds it", W + "brief.js", 'if (event.key === "Enter" && !event.ctrlKey && !event.metaKey && !event.isComposing) { event.preventDefault(); pick(link.value); }', 'if (event.key === "Enter") { event.preventDefault(); pick(link.value); }'),
    ("an answer that comes after the Brief closed is used", W + "brief.js", "    if (!at || at.from !== mine) return;  // closed, or another place opened, while it was asked\n", ""),
    ("the list stays open once one was added", W + "brief.js", "    at.from = null;\n    take([giving.fromPlace(got)]);", "    take([giving.fromPlace(got)]);"),
    ("the Brief calls a fetched file a note", W + "brief.js", '(one.kind === "file" ? ". Read just now and kept on this computer. It will be added to this Space."', '(false ? ". Read just now and kept on this computer. It will be added to this Space."'),
    ("From a place is offered outside the app", W + "brief.js", "...(inApp ? givers.map(", "...(true ? givers.map("),
    ("Paste text leaves a place's list open", W + "brief.js", "Object.assign(at, { pasting: true, from: null }); draw(); }", "Object.assign(at, { pasting: true }); draw(); }"),
    ("a fetched file is given as words", W + "giving.js", 'return told.kind === "file" ? { ...more, kind: "file", where: told.path } : ', "return false ? { ...more, kind: \"file\", where: told.path } : "),
    ("how much a fetched thing says is not kept with it", W + "giving.js", "words: told.words || 0, minutes: told.minutes || 0 };", "words: 0, minutes: 0 };"),
]

copy = Path(tempfile.mkdtemp(prefix="noir-planted-"))
for name in ("concierge", "tests"):
    shutil.copytree(ROOT / name, copy / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
for name in ("pyproject.toml", "pytest.ini", "conftest.py"):
    if (ROOT / name).exists():
        shutil.copy2(ROOT / name, copy / name)
env = dict(os.environ, LOCALAPPDATA=tempfile.mkdtemp(prefix="noir-planted-data-"), PYTHONIOENCODING="utf-8", PYTHONPATH=str(copy))
only = sys.argv[1:]
missed, caught, absent = [], 0, []


def run() -> bool:
    done = subprocess.run([sys.executable, "-m", "pytest", *TESTS, "-q", "-x", "-p", "no:cacheprovider"], cwd=copy, env=env, capture_output=True, text=True, encoding="utf-8", timeout=900)
    return done.returncode == 0


if not only:
    assert run(), "the tests must pass in the copy before anything is planted"
    print("the tests pass in the copy with nothing planted", flush=True)
for what, name, old, new in FAULTS:
    if only and not any(word in what for word in only):
        continue
    path = copy / name
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    ending = "\r\n" if "\r\n" in text else "\n"
    old, new = old.replace("\n", ending), new.replace("\n", ending)
    if text.count(old) != 1:
        absent.append(f"{what} ({text.count(old)} places)")
        print("NOT PLANTED  " + what, flush=True)
        continue
    try:
        path.write_bytes(text.replace(old, new).encode("utf-8"))
        passed = run()
    finally:
        path.write_bytes(raw)
    if passed:
        missed.append(what)
    else:
        caught += 1
    print(("MISSED  " if passed else "caught  ") + what, flush=True)
shutil.rmtree(copy, ignore_errors=True)
print(f"\n{caught} of {len(FAULTS) if not only else caught + len(missed)} caught; missed: {missed or 'none'}; not planted: {absent or 'none'}")
