"""Faults planted one at a time in what was built on 23 December 2026 for Noir's own browser as a way in to Canvas: the
browser Noir starts and the little it is ever told, the reading it makes, the sign-in in a window nothing drives, how
the connections keep and tell of it, and the page's card, sheet and offer. Each is run against the tests of those. A
fault no test catches is a gap in the tests.

    python evals/school/own-browser/planted_faults.py [log]        # from the repository's top; prints what was caught
    NOIR_DRY=1 python evals/school/own-browser/planted_faults.py   # only whether each line is there once; nothing is changed

Every file is put back as it was whatever happens, and checked to be."""
import hashlib, io, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
WEB = "concierge/ui/workspace/web/"
OWN = "concierge/browser/own.py"
ALL = "concierge/connections/__init__.py"
CANVAS = "concierge/connections/canvas.py"
SHAPE = "concierge/connections/shape.py"
FAULTS = [
    # ---- the browser, and the little it is ever told
    ("the driven browser may be told anything", OWN, "        if method not in MAY_SEND:  # whatever asks", "        if False:  # whatever asks"),
    ("the driven browser may be asked for its cookies", OWN, '"Network.loadNetworkResource", "IO.read", "IO.close", "Browser.close"})', '"Network.loadNetworkResource", "IO.read", "IO.close", "Browser.close", "Network.getAllCookies"})'),
    ("a script that is none of the three may be run", OWN, "        if not any(script is one for one in SCRIPTS):\n            raise Trouble(NOT_STARTED)\n", ""),
    ("an address that is no list address is asked", OWN, '        if not path.startswith("/api/v1/"):\n            return {"error": True}\n', ""),
    ("the reading browser has a window", OWN, 'NO_WINDOW = ("--headless=new", "--disable-sync"', 'NO_WINDOW = ("--disable-sync"'),
    ("the reading browser is driven by a port", OWN, '"--remote-debugging-pipe", f"--remote-debugging-io-pipes={handles[0]},{handles[1]}"', '"--remote-debugging-port=9222"'),
    ("the sign-in window can be driven", OWN, '*QUIET, *switches, "--new-window", address]', '*QUIET, *switches, "--remote-debugging-port=9222", "--new-window", address]'),
    ("the tabs it had open are opened again", OWN, '    shutil.rmtree(Path(profile) / "Default" / "Sessions", ignore_errors=True)', "    pass"),
    ("tabs are not forgotten before a reading", OWN, '        forget_tabs(profile)\n        browser = Driven(self._starter.driven(exe, profile), self._nap)\n        state, why, signed = "unreached", "", False', '        browser = Driven(self._starter.driven(exe, profile), self._nap)\n        state, why, signed = "unreached", "", False'),
    ("tabs are not forgotten before the window opens", OWN, "                    forget_tabs(profile)\n                    self._window = self._starter.window(", "                    self._window = self._starter.window("),
    ("tabs are not forgotten before the setting is made", OWN, "        profile.mkdir(parents=True, exist_ok=True)\n        forget_tabs(profile)\n", "        profile.mkdir(parents=True, exist_ok=True)\n"),
    ("a question follows a redirect", OWN, 'redirect: "manual", cache: "no-store"', 'redirect: "follow", cache: "no-store"'),
    ("a question is not a GET", OWN, 'method: "GET", credentials: "include"', 'method: "POST", credentials: "include"'),
    ("a page still loading is asked from", OWN, 'if ready == "complete" and origin not in ("", "null"):', 'if origin not in ("", "null"):'),
    ("a page of nowhere is asked from", OWN, 'if ready == "complete" and origin not in ("", "null"):', 'if ready == "complete":'),
    ("any address is opened in the driven browser", OWN, "        if not A_SITE.match(site):\n            raise Trouble(NOT_A_SITE)\n", ""),
    # ---- asking the site
    ("a next page at another site is followed", OWN, 'if (there.scheme, there.netloc) != (here.scheme, here.netloc) or not there.path.startswith("/api/v1/"):', 'if not there.path.startswith("/api/v1/"):'),
    ("a next page that is no list address is followed", OWN, 'if (there.scheme, there.netloc) != (here.scheme, here.netloc) or not there.path.startswith("/api/v1/"):', "if (there.scheme, there.netloc) != (here.scheme, here.netloc):"),
    ("a redirect is not signed out", OWN, 'if got.get("type") == "opaqueredirect" or status == 401 or 300 <= status < 400:', "if status == 401:"),
    ("a 401 is not signed out", OWN, 'if got.get("type") == "opaqueredirect" or status == 401 or 300 <= status < 400:', 'if got.get("type") == "opaqueredirect" or 300 <= status < 400:'),
    ("a 429 is not slow", OWN, "if status == 429 or (status == 403 and SLOWED.search(body)):", "if status == 403 and SLOWED.search(body):"),
    ("a 403 that says rate limit is refused", OWN, "if status == 429 or (status == 403 and SLOWED.search(body)):", "if status == 429:"),
    ("a check for a person does not stop it", OWN, '    if PERSON_CHECK.search(body[:20000]) and not JSON_START.match(body):\n        return {"how": "stopped", "why": PERSON}\n', ""),
    ("a list that mentions a captcha stops it", OWN, "if PERSON_CHECK.search(body[:20000]) and not JSON_START.match(body):", "if PERSON_CHECK.search(body[:20000]):"),
    ("the site's guard is not taken off", OWN, 'data = json.loads(GUARD.sub("", body, count=1))', "data = json.loads(body)"),
    ("a server's trouble is not unreached", OWN, 'return {"how": "unreached" if status >= 500 else "not_it"}', 'return {"how": "not_it"}'),
    ("a list that is no list is taken", OWN, '        if not isinstance(got["data"], list):\n            return {"how": "not_it", "why": "", "rows": rows}\n', '        if not isinstance(got["data"], list):\n            got["data"] = []\n'),
    # ---- the reading
    ("a course restricted by its dates is read", OWN, ' and not row.get("access_restricted_by_date")]', "]"),
    ("a past course's work is asked for", OWN, "mine = [row for row, yes in zip(open_ones, whole) if yes][:MOST_COURSES]", "mine = open_ones[:MOST_COURSES]"),
    ("a finished course already listed is handed on twice", OWN, 'if isinstance(row, dict) and _ident(row.get("id")) and _ident(row.get("id")) not in known:', 'if isinstance(row, dict) and _ident(row.get("id")):'),
    ("a past course's syllabus is handed on", OWN, '"syllabus": "" if skipped else _text(row.get("syllabus_body"), MOST_TEXT)', '"syllabus": _text(row.get("syllabus_body"), MOST_TEXT)'),
    ("a stop at the finished courses goes on", OWN, '    if finished["how"] in STOPS:\n        return finished["how"], finished["why"]\n', ""),
    ("a stop at a course's work goes on", OWN, '        if groups["how"] in STOPS:\n            return groups["how"], groups["why"]\n', ""),
    ("a stop at a course's materials goes on", OWN, '        if modules["how"] in STOPS:\n            return modules["how"], modules["why"]\n', ""),
    ("a course nothing could be read of is handed over empty", OWN, '        if groups["how"] == "ok" or modules["how"] == "ok":\n            hear(', "        if True:\n            hear("),
    ("the reading lists only the courses read whole", OWN, '"listed": [_ident(row.get("id")) for row in [*mine, *past]]', '"listed": [_ident(row.get("id")) for row in mine]'),
    ("someone the site doesn't name is signed in", OWN, 'return ("ok", "") if isinstance(who["data"], dict) and _ident(who["data"].get("id")) else ("not_it", "")', 'return ("ok", "")'),
    ("a quiz by how it is handed in is not said", OWN, '"quiz": row.get("is_quiz_assignment") is True or "online_quiz" in types', '"quiz": row.get("is_quiz_assignment") is True'),
    ("courses of the newest term begun are not read once it is over", OWN, "return [end is None or end >= at or (newest is not None and start == newest) for start, end in spans]", "return [end is None or end >= at for start, end in spans]"),
    ("a course's own dates come before its term's", OWN, 'of = term if term.get("start_at") or term.get("end_at") else row', "of = row"),
    # ---- a file
    ("a locked file is fetched", OWN, '    if said.get("locked_for_user") is True:\n        failed("The file is locked for now.")\n        return ""\n', ""),
    ("a file too big by its own record is fetched", OWN, '    if _number(said.get("size")) is not None and said["size"] > MOST_FILE_BYTES:\n        failed("It is too big for Noir to keep.")\n        return ""\n', ""),
    ("a file is fetched without https", OWN, 'if not where or where.scheme != "https" or not where.hostname:', "if not where or not where.hostname:"),
    ("a file is fetched from any site", OWN, "    if where.netloc != urlsplit(origin).netloc and not where.hostname.endswith(FILE_STORES):", "    if False:"),
    ("a file at the site itself is refused", OWN, "    if where.netloc != urlsplit(origin).netloc and not where.hostname.endswith(FILE_STORES):", "    if not where.hostname.endswith(FILE_STORES):"),
    # (The first play planted "an empty file is kept": what keeps a file says so itself (host.py), with the same words, so the line here did nothing and is gone.)
    ("a file bigger than its own record said is kept", OWN, '    elif len(raw) > MOST_FILE_BYTES:\n        failed("It is too big for Noir to keep.")\n', ""),
    ("a stop while a file is asked for goes on", OWN, '        if about["how"] in STOPS:\n            return about["how"]\n', ""),
    ("a file that did not load is kept", OWN, "        return whole if fine else None", "        return whole"),
    ("a file's stream is left open", OWN, '                self._driven.send("IO.close", {"handle": stream}, self._session)', "                pass"),
    ("a file gone from the site is said as nothing", OWN, '''failed("The site no longer has this file." if about["how"] == "gone" else''', '''failed("The site didn't say where this file is." if about["how"] == "gone" else'''),
    # ---- the sign-in
    ("any address is opened in the sign-in window", OWN, '        if not A_SITE.match(str(site)):\n            return {"ok": False, "why": NOT_A_SITE}\n        found = self._found()', "        found = self._found()"),
    ("two sign-ins at once", OWN, '            if self._doing in ("signing", "checking"):\n                return {"ok": False, "why": ALREADY_SIGNING}\n', ""),
    ("with no browser a sign-in begins", OWN, '        if not found:\n            return {"ok": False, "why": NO_BROWSER}\n', ""),
    ("the site is asked though the sign-in was given up", OWN, '                    if not self._given_up:\n                        self._doing = "checking"', '                    if True:\n                        self._doing = "checking"'),
    ("a sign-in given up is said as one that failed", OWN, '                if self._given_up:\n                    how, why = "given_up", ""\n', ""),
    ("a browser that won't keep a sign-in is signed in to", OWN, "        if not kept:\n            return NOT_KEPT\n", ""),
    ("the setting is taken as made on its word alone", OWN, 'if said.get("ok") is True and said.get("now") == 1:', 'if said.get("ok") is True:'),
    ("the setting is made again at every sign-in", OWN, '        if name in self._about().get("prepared", []) and profile.is_dir():\n            return ""\n', ""),
    ("that the browser was set is not written down", OWN, '        self._note(prepared=sorted({*self._about().get("prepared", []), name}))\n', ""),
    ("the card is not told when the window has closed", OWN, "                        if moved:\n", "                        if False:\n"),
    ("a site whose address leads elsewhere is read", OWN, "            if tab.origin != site:\n", "            if False:\n"),
    ("a first sign-in that didn't take leaves how it went", OWN, "        if signed or not first:  # a first sign-in", "        if True:  # a first sign-in"),
    ("the site signed in to is not written down", OWN, "                    if first:  # the sign-in is kept now", "                    if False:  # the sign-in is kept now"),
    # (The first play planted "giving up with no sign-in under way marks one given up": the guard it took out did nothing, and is gone.)
    # ---- reading by itself
    ("files are asked for after a reading that failed", OWN, 'for one in files if state == "read" else []:', "for one in files:"),
    ("a stop while files are fetched goes on", OWN, '                        if stopped:\n                            state, why = stopped, ""\n                            break\n', ""),
    ("signed out or turned away, it reads by itself", OWN, '        if state not in ("read", "unreached", "slow"):\n            return False\n', ""),
    ("it reads at every look", OWN, '        return since >= (SLOW_SECONDS if state == "slow" else EVERY_SECONDS)', "        return True"),
    ("asked for fewer requests, it reads again in half an hour", OWN, '        return since >= (SLOW_SECONDS if state == "slow" else EVERY_SECONDS)', "        return since >= EVERY_SECONDS"),
    ("it never reads by itself", OWN, '        return since >= (SLOW_SECONDS if state == "slow" else EVERY_SECONDS)', "        return False"),
    ("files are asked for while signed out", OWN, 'if not reading and not (wanted and stands.get("state") == "read"):', "if not reading and not wanted:"),
    ("another browser than the one signed in to is read with", OWN, 'if found[0] != name or found[0] not in about.get("prepared", []) or not self._profile(found[0]).is_dir():', "if False:"),
    ("a reading asked for stays asked for", OWN, "                self._asked = False\n                self._wanted = [one for one in self._wanted if one not in wanted]", "                self._wanted = [one for one in self._wanted if one not in wanted]"),
    ("files asked for stay asked for", OWN, "                self._wanted = [one for one in self._wanted if one not in wanted]  # each was fetched", "                pass  # each was fetched"),
    ("a file is asked for by anything but numbers", OWN, 'if A_NUMBER.fullmatch(mine["course"]) and A_NUMBER.fullmatch(mine["file"]) and mine not in self._wanted and', "if mine not in self._wanted and"),
    ("a file already kept is asked for again", OWN, '''mine not in self._wanted and f"{mine['course']}/{mine['file']}" not in got:''', "mine not in self._wanted:"),
    ("asking again does not forget that a file failed", OWN, '            index.pop(f"{course}/{file}")\n', ""),
    ("disconnected, the browser's folder stays", OWN, "                shutil.rmtree(self.folder, ignore_errors=True)\n", ""),
    ("with no browser left nothing says so", OWN, 'self._doing or ("no_browser" if not found else stands.get("state") or "none")', 'self._doing or stands.get("state") or "none"'),
    ("Noir closing leaves the sign-in window open", OWN, "        self._wake.set()\n        self.cancel()\n", "        self._wake.set()\n"),
    ("who read is not said with a reading", OWN, '        self._host.status["version"] = VERSION  # who read, said with each reading\n', ""),
    # ---- the connections
    ("a second sign-in window where one is open", ALL, "        if waiting:  # its window is open already: brought forward, never a second one\n            self._own.show()\n            return {\"ok\": True, \"waiting\": True, \"window\": True, \"listing\": self.listing()}\n", ""),
    ("a sign-in given up on is kept when it comes back", ALL, "            if self._signing.get(key) is not signing:\n                return  # given up on meanwhile: nothing is kept\n", ""),
    ("not signed in, the place is connected", ALL, "        if not signed:\n            self._fail(key, signing, OWN_WHY_NOT.get(how) or why or NOT_UNDERSTOOD.format(name=place.name))\n            return\n", ""),
    ("signed in again, what was kept is thrown away", ALL, "        if not again:  # signed in again the same way, what is kept stays as it is", "        if True:  # signed in again the same way, what is kept stays as it is"),
    ("why a sign-in came to nothing is not said in its own sentence", ALL, "self._fail(key, signing, OWN_WHY_NOT.get(how) or why or", "self._fail(key, signing, why or"),
    ("disconnected, Noir's browser keeps its sign-in", ALL, "            if owned:  # Noir's own browser is forgotten whole", "            if False:  # Noir's own browser is forgotten whole"),
    # (The first play planted "signing in again agrees a second time": signed in again the same way, what is kept stays, so the yes handed along was never used. It is gone.)
    ("signing in again is refused for this way", ALL, "            if not way or not (way.signs_in or way.own):", "            if not way or not way.signs_in:"),
    ("the window being waited for is not brought forward", ALL, 'signing.get("cancel"):  # the window of Noir\'s own browser, brought forward', "False:  # the window of Noir's own browser, brought forward"),
    ("asked about, Noir's browser is not told to read", ALL, "            if asked and way.own and not self.practice:", "            if False:"),
    ("the helper is asked in place of Noir's browser", ALL, "        return self._own if way.own else self._helper", "        return self._helper"),
    ("how Noir's browser stands is not told to the page", ALL, '                      **({"own": own} if own else {}),\n', ""),
    ("signed out is not said where what is due is listed", ALL, ' or bool(own and own["state"] == "signed_out"),', ","),
    ("turned away is not said as stopped", ALL, ' or bool(own and own["state"] == "stopped"),  # it turned', ",  # it turned"),
    ("what it needs of the user is not said", ALL, '"error": (needs or one.get("error", "")) if one else ""', '"error": one.get("error", "") if one else ""'),
    ("the host of a kept link is not offered as the address", ALL, " or self._host_kept(place, way, one)) if one and way else \"\"", ") if one and way else \"\""),
    ("a kept link is told whole to the page", ALL, "                    host = parts.netloc\n", "                    host = parts.geturl()\n"),
    ("a kept link's host is not looked at again when the link changed", ALL, "        self._hosts.clear()  # what is connected changed", "        pass  # what is connected changed"),
    ("a window open does not start Noir's browser reading", ALL, "            self._own.start()  # Noir's own browser reads by itself", "            pass  # Noir's own browser reads by itself"),
    ("Noir closing leaves its browser's sign-in window", ALL, "        self._own.stop()  # its sign-in window is closed", "        pass  # its sign-in window is closed"),
    ("what Noir's browser read is not picked up by itself", ALL, "                    for own in (False, True):", "                    for own in (False,):"),
    ("checking the sign-in is not said", ALL, 'and self._own.status()["state"] == "checking" else {})}', "and False else {})}"),
    ("giving up leaves the sign-in window open", ALL, '        if signing.get("cancel"):  # the sign-in window of Noir\'s own browser: closed', "        if False:  # the sign-in window of Noir's own browser: closed"),
    ("this way is connected like one with a token", ALL, "        if chosen.own:\n            return self._connect_own(place, chosen, given)\n", ""),
    ("a waiting sign-in in Noir's browser is not said to be in a window", ALL, '(place.way(signing["way"]).window or place.way(signing["way"]).own) else {}),', '(place.way(signing["way"]).window) else {}),'),
    # ---- Canvas's own way
    ("the way is no way that reads Canvas whole", CANVAS, "WHOLE = (BROWSER, OWN)", "WHOLE = (BROWSER,)"),
    ("a way with a browser of Noir's own is not one read whole", SHAPE, "return self.helper or self.own", "return self.helper"),
    # ---- the page
    ("its own card is not drawn", "connections.js", "    if (one.state.connected && one.state.own) return ownCard(one);\n", ""),
    ("Sign in again is offered where the site turned it away", "connections.js", 'const signs = ["signed_out", "none"].includes(own.state) && !waits ?', "const signs = !waits ?"),
    ("Sign in again is offered while its window is open", "connections.js", 'const signs = ["signed_out", "none"].includes(own.state) && !waits ?', 'const signs = ["signed_out", "none"].includes(own.state) ?'),
    ("signed out, the card does not say it needs the sign-in", "connections.js", ': ["signed_out", "none"].includes(own.state) ? ["wait", "Needs your sign-in"]', ': ["none"].includes(own.state) ? ["wait", "Needs your sign-in"]'),
    ("a site that will be tried again is said to need the user", "connections.js", '["slow", "unreached"].includes(own.state) ? ["wait", "Will try again"] : ["wait", "Needs you"]', '["wait", "Needs you"]'),
    ("while it reads the card does not say so", "connections.js", '["reading", "checking"].includes(own.state) ? ["go", own.says] : own.state === "read"', 'own.state === "read"'),
    ("turned away, the card says it reads by itself", "connections.js", 'own.state === "read" ? ["go", "Reading by itself"]', 'own.state !== "signed_out" ? ["go", "Reading by itself"]'),
    ("the next reading is promised while signed out", "connections.js", 'const next = own.state === "read" && own.at ?', "const next = own.at ?"),
    ("what it needs is not on its card", "connections.js", 'state.error ? el("p", "part-quiet bad", state.error) : null, ...signing(one),\n      el("div", "settings-actions", signs, again,', '...signing(one),\n      el("div", "settings-actions", signs, again,'),
    ("a sign-in being waited for is not on its card", "connections.js", 'state.error ? el("p", "part-quiet bad", state.error) : null, ...signing(one),\n      el("div", "settings-actions", signs, again,', 'state.error ? el("p", "part-quiet bad", state.error) : null,\n      el("div", "settings-actions", signs, again,'),
    ("while the sign-in is checked the card offers buttons", "connections.js", "      if (state.says) return [el(\"p\", \"notice\", `${state.says}…`)];\n", ""),
    ("Read now can be pressed while the sign-in window is open", "connections.js", 'again.disabled = reading || waits || ["reading", "checking"].includes(own.state);', 'again.disabled = reading || ["reading", "checking"].includes(own.state);'),
    ("the form asks for the address a second time", "connections.js", "fields.replaceChildren(...(chosen.consent ? [] : chosen.settings).flatMap((setting) => {", "fields.replaceChildren(...chosen.settings.flatMap((setting) => {"),
    ("the address is not filled in from what is connected", "connections.js", 'const known = setting.kind === "address" ? one.state.site || "" : "";', 'const known = "";'),
    ("a secret's box is filled in from the site", "connections.js", 'const known = setting.kind === "address" ? one.state.site || "" : "";', 'const known = one.state.site || "";'),
    ("after the yes the toast is not the way's own words", "connections.js", "toast(done.waiting ? (way.own && consent.waiting) ||", "toast(done.waiting ? false ||"),
    ("another place's sheet says this way's words", "connections.js", "toast(done.waiting ? (way.own && consent.waiting) ||", "toast(done.waiting ? consent.waiting ||"),
    ("signing in again another place says this way's words", "connections.js", "(way && way.own && way.consent && way.consent.waiting) ||", "(way && way.consent && way.consent.waiting) ||"),
    ("the helper is offered before Noir's own browser", "connections.js", ".sort((a, b) => Number(b.own) - Number(a.own))[0]", ".sort((a, b) => Number(a.own) - Number(b.own))[0]"),
    ("a fuller way is offered to a place read whole", "connections.js", "const lacks = (one) => !one.state.gives && !(one.ways || []).some((way) => way.key === one.state.way && (way.own || way.helper));", "const lacks = (one) => !one.state.gives;"),
    ("the offer's button spells the way's name out", "connections.js", 'each.way.own ? "that way" : each.way.label.toLowerCase()', "each.way.label.toLowerCase()"),
    ("the offer's sentence is not the way's own", "connections.js", "${each.way.offer || `Read ${each.way.label.toLowerCase()}`}", "${`Read ${each.way.label.toLowerCase()}`}"),
    ("connected by this way the toast speaks of the user's browser", "connections.js", "way.own ? `${one.name} is connected.` : `${one.name}: the steps", "false ? `${one.name} is connected.` : `${one.name}: the steps"),
    ("a reading by Noir's browser does not ask again what a thing asks", "coursework.js", "    const read = (told.connections || []).map((one) => [one.state.checked, one.state.helper ? one.state.helper.mark : one.state.own ? one.state.own.mark : \"\"]);", "    const read = (told.connections || []).map((one) => [one.state.checked, one.state.helper ? one.state.helper.mark : \"\"]);"),
    ("a reading by Noir's browser does not draw the Assignments page again", "coursework.js", "    const mark = JSON.stringify((told.connections || []).map((one) => [one.state.checked, one.state.helper ? one.state.helper.mark : one.state.own ? one.state.own.mark : \"\"]));", "    const mark = JSON.stringify((told.connections || []).map((one) => [one.state.checked, one.state.helper ? one.state.helper.mark : \"\"]));"),
    ("under What it asks the offer is not the way's own sentence", "coursework.js", "each.way.own ? places().offerSays(each) : `Noir can bring", "false ? places().offerSays(each) : `Noir can bring"),
]
TESTS = ["tests/test_own_browser.py", "tests/test_workspace_reader.py", "tests/test_course_reader.py", "tests/test_connections.py", "tests/test_workspace_due.py", "tests/test_workspace_shell.py",
         "tests/test_workspace_coursework.py", "tests/test_workspace_gradescope.py", "tests/test_workspace_panopto.py", "tests/test_platforms.py"]
if os.environ.get("NOIR_ONLY"):  # only these, by their labels: to plant again the ones a first play missed
    FAULTS = [fault for fault in FAULTS if fault[0] in os.environ["NOIR_ONLY"].split("|")]
env = dict(os.environ, LOCALAPPDATA=os.environ.get("LOCALAPPDATA", ""), PYTHONIOENCODING="utf-8")
place = lambda name: name if "/" in name else WEB + name
names = sorted({place(name) for _, name, _, _ in FAULTS})
kept = {name: io.open(name, encoding="utf-8", newline="").read() for name in names}
digest = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()
caught, missed, bad, lines = 0, [], [], []
if os.environ.get("NOIR_DRY"):
    for label, name, old, new in FAULTS:
        times = kept[place(name)].replace("\r\n", "\n").count(old)
        if times != 1:
            print(f"{times} times: {label}")
    print(f"{len(FAULTS)} faults looked at; nothing was changed")
    sys.exit(0)
try:
    for label, name, old, new in FAULTS:
        name = place(name)
        text = kept[name]
        unix = text.replace("\r\n", "\n")
        if unix.count(old) != 1:
            bad.append((label, unix.count(old)))
            continue
        planted = unix.replace(old, new)
        io.open(name, "w", encoding="utf-8", newline="").write(planted.replace("\n", "\r\n") if "\r\n" in text else planted)
        try:
            done = subprocess.run([sys.executable, "-m", "pytest", *TESTS, "-p", "no:cacheprovider", "-q", "-x"], capture_output=True, text=True, encoding="utf-8", env=env)
        finally:
            io.open(name, "w", encoding="utf-8", newline="").write(text)
        if done.returncode != 0:
            caught += 1
            lines.append(f"caught  {label}")
        else:
            missed.append(label)
            lines.append(f"MISSED  {label}")
        print(lines[-1], flush=True)
finally:
    for name, text in kept.items():
        io.open(name, "w", encoding="utf-8", newline="").write(text)
    same = all(digest(io.open(name, encoding="utf-8", newline="").read()) == digest(text) for name, text in kept.items())
tail = [f"{caught} of {len(FAULTS) - len(bad)} caught", f"missed: {missed}", f"not planted (the line isn't there once): {bad}", f"every file as it was: {same}"]
print("\n".join(tail))
if len(sys.argv) > 1:
    io.open(sys.argv[1], "w", encoding="utf-8").write("\n".join(lines + tail) + "\n")
