"""Faults planted one at a time in the course reader (23 December 2026): the helper in the user's browser, the small
program it hands Noir what it read through, Noir's reading of that, the Canvas way "Through your browser", and the
questions view of the Assignments page. Each is run against the tests of those. A fault no test catches is a gap in
the tests.

    python evals/school/course-reader/planted_faults.py [log]        # from the repository's top; prints what was caught

Every file is put back as it was whatever happens, and checked to be."""
import hashlib, io, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
WEB = "concierge/ui/workspace/web/"
HELPER = "concierge/browser/extension/background.js"
HOST = "concierge/browser/host.py"
NOIRS = "concierge/browser/__init__.py"
MARKUP = "concierge/connections/markup.py"
SPLIT = "concierge/connections/questions.py"
WHOLE = "concierge/connections/canvas_whole.py"
CANVAS = "concierge/connections/canvas.py"
ALL = "concierge/connections/__init__.py"
FAULTS = [
    # ---- the helper: what it may ask, and when
    ("the helper posts", HELPER, 'answer = await fetch(origin + path, { method: "GET",', 'answer = await fetch(origin + path, { method: "POST",'),
    ("an answer that points elsewhere is followed", HELPER, 'credentials: "include", redirect: "manual", cache: "no-store", headers: { Accept: "application/json+canvas-string-ids', 'credentials: "include", redirect: "follow", cache: "no-store", headers: { Accept: "application/json+canvas-string-ids'),
    ("a next page at another site is asked", HELPER, 'return next.origin === origin && next.pathname.startsWith("/api/v1/") ? next.pathname + next.search : "";', 'return next.href.replace(origin, "");'),
    ("a site not allowed is read", HELPER, "  if (!(await allowed(origin))) { await note(origin, null); return; }\n", ""),
    ("a permission set by hand is read", HELPER, 'if (!asked || !(added.origins || []).includes(asked + "/*")) return;', 'if (!(added.origins || []).length) return; const asked2 = asked || added.origins[0].slice(0, -2); if (!asked) { await note(asked2, { state: "waiting", why: "", at: now() }); work(asked2); return; }'),
    ("signed out goes on reading", HELPER, 'if (answer.type === "opaqueredirect" || answer.status === 401 || (answer.status >= 300 && answer.status < 400)) return { how: "signed_out" };', 'if (answer.status === 499) return { how: "signed_out" };'),
    ("a check for a person is not a stop", HELPER, 'if (PERSON_CHECK.test(body.slice(0, 20000)) && !/^\\s*(?:while\\(1\\);)?\\s*[[{]/.test(body)) return { how: "stopped", why: "It asked to prove a person is there." };', ""),
    ("stopped is read again on the timer", HELPER, 'if (paused || one.state === "stopped") continue;', "if (paused) continue;"),
    ("slowed is read again at once", HELPER, "    if (one.next && Date.now() < one.next) continue;\n", ""),
    ("every alarm reads", HELPER, "const due = Date.now() - (one.tried || 0) >= EVERY_MS;", "const due = true;"),
    ("paused still reads", HELPER, 'if (paused || one.state === "stopped") continue;', 'if (one.state === "stopped") continue;'),
    ("paused still fetches files", HELPER, "  if (paused) return;\n  for (const order of orders.files)", "  for (const order of orders.files)"),
    ("the same order is read twice", HELPER, "  if (asked) await chrome.storage.local.set({ ordered: orders.read });\n", ""),
    ("it reads with nobody to hand it to", HELPER, "  if (!linked) { link(); return; }\n", ""),
    ("the line is tried again at once", HELPER, "  if (lost && Date.now() - lost < RELINK_MS) return null;\n", ""),
    ("a reading Noir didn't get is called read", HELPER, "if (!send({ type: \"read\", site: origin, kind: KIND, listed: mine.map((row) => ident(row.id)), report })) return unsent();", "send({ type: \"read\", site: origin, kind: KIND, listed: mine.map((row) => ident(row.id)), report });"),
    ("a web page may ask the helper", HELPER, "  if (!own) return false;\n", ""),
    ("an order's own address is used", HELPER, "  const about = await ask(site, LISTS.file(ident(course), ident(which)));", "  const about = await ask(site, order.url ? new URL(order.url).pathname : LISTS.file(ident(course), ident(which)));"),
    ("an order that is not two numbers is taken", HELPER, "files.filter((one) => one && secure(one.site) && ident(one.course) && ident(one.file))", "files.filter((one) => one && secure(one.site))"),
    ("a file is fetched while signed out", HELPER, '  if (sites[site].state !== "read") return;', "  if (false) return;"),
    ("a file too big is downloaded", HELPER, '  if (number(said.size) !== null && said.size > MOST_FILE_BYTES) return failed("It is too big for Noir to keep.");\n', ""),
    ("every field of a course is handed on", HELPER, "    const course = { ...courseOf(row), groups: [], modules: [], trouble: {} };", "    const course = { ...row, ...courseOf(row), groups: [], modules: [], trouble: {} };"),
    ("every field of an assignment is handed on", HELPER, "  return {\n    id: ident(row.id), name: text(row.name), description:", "  return {\n    ...row, id: ident(row.id), name: text(row.name), description:"),
    ("a course's name is kept in the browser", HELPER, "  await note(origin, { state: \"reading\", why: \"\" });", "  await note(origin, { state: \"reading\", why: \"\" }); await chrome.storage.local.set({ last: \"Introductory Biology\" });"),
    ("a course with one list refused is dropped", HELPER, 'if ((groups.how === "ok" || modules.how === "ok") && !send(', 'if ((groups.how === "ok" && modules.how === "ok") && !send('),
    ("forgetting a site keeps the permission", HELPER, "      try { await chrome.permissions.remove({ origins: [origin + \"/*\"] }); } catch (_) { /* it is forgotten here all the same */ }\n", ""),
    ("a permission taken back is still read", HELPER, "  for (const origin of Object.keys(sites)) if ((removed.origins || []).includes(origin + \"/*\")) await note(origin, null);", ""),
    # ---- the small program
    ("the program answers any extension", HOST, "    if len(argv) < 2 or argv[1] != ORIGIN:\n        return 2\n", "    if len(argv) < 2:\n        return 2\n"),
    ("an order's address is passed on", HOST, 'files.append({"site": one["site"], "course": str(one["course"]), "file": str(one["file"])})', "files.append(dict(one))"),
    ("an order that is no number is passed on", HOST, 'A_SITE.match(str(one.get("site", ""))) and A_NUMBER.match(str(one.get("course", ""))) and A_NUMBER.match(str(one.get("file", "")))', 'A_SITE.match(str(one.get("site", "")))'),
    ("a file's own name can leave its folder", HOST, '                name = safe_name(message.get("name"))', '                name = str(message.get("name"))'),
    ("a course number that is no number is kept", HOST, '        if not A_SITE.match(site) or not A_NUMBER.match(course) or not A_NUMBER.match(ident):\n            return\n        base = self.folder / "sites" / site_dir(site)', '        if not A_SITE.match(site):\n            return\n        base = self.folder / "sites" / site_dir(site)'),
    ("a course not read this time is dropped", HOST, 'courses = [read[one] if one in read else {**before[one], "stale": True} for one in listed if one in read or one in before]', "courses = [read[one] for one in listed if one in read]"),
    ("a course the site no longer lists stays", HOST, 'courses = [read[one] if one in read else {**before[one], "stale": True} for one in listed if one in read or one in before]', 'courses = [read[one] if one in read else {**before[one], "stale": True} for one in dict.fromkeys(listed + list(before)) if one in read or one in before]'),
    ("orders are told at every look", HOST, "        if always or orders != self.told:", "        if True:"),
    ("what was fetched is ordered again", HOST, "                if f\"{one['course']}/{one['file']}\" not in got:\n", "                if True:\n"),
    # ---- Noir's side of the helper
    ("another extension may start the program", NOIRS, '"allowed_origins": [ORIGIN]', '"allowed_origins": [ORIGIN, "chrome-extension://*/"]'),
    ("removing leaves the program named", NOIRS, "                self._registry.delete(f\"{key}\\\\{HOST_NAME}\")", "                pass"),
    ("removing deletes fetched files", NOIRS, '*self.folder.glob("sites/*/read.json")]:', '*self.folder.glob("sites/*/*")]:'),
    ("a helper last heard long ago is there", NOIRS, ").total_seconds() < SEEN_SECONDS", ").total_seconds() < 10 ** 9"),
    ("an index can name a file outside", NOIRS, "                if where.resolve() in kept.parents and kept.is_file():", "                if kept.is_file():"),
    ("a failed file is asked for at every reading", NOIRS, "        kept = [one for one in kept if f\"{one.get('course')}/{one.get('file')}\" not in read_json(", "        kept = [one for one in kept if None is read_json("),
    ("an order that is no number is kept", NOIRS, '            if mine["course"].isdigit() and mine["file"].isdigit() and mine not in kept:', "            if mine not in kept:"),
    # ---- a page read, and its questions
    ("hidden words are not found", MARKUP, "def hidden_in(", "def hidden_in(blocks):\n    return []\n\n\ndef _hidden_in_was("),
    ("hidden words stay in what is worked from", MARKUP, "def without_hidden(", "def without_hidden(blocks):\n    return blocks\n\n\ndef _without_hidden_was("),
    ("a link elsewhere is a file of this site", MARKUP, "            match = A_FILE.search(where.path + \"/\") if where and (not home or where.netloc.lower() == home) else None", "            match = A_FILE.search(where.path + \"/\") if where else None"),
    ("steps for handing in are questions", SPLIT, "def _unlabelled(", "def _unlabelled(*given):\n    return False\n\n\ndef _unlabelled_was("),
    # ---- Noir's reading
    ("a quiz is not said to be unreadable", WHOLE, "A_QUIZ = ", "A_QUIZ_WAS = "),
    ("files are fetched for work long past", WHOLE, "FILE_BACK_DAYS = 14", "FILE_BACK_DAYS = 400"),
    ("files are fetched for work far ahead", WHOLE, "FILE_DAYS = 21", "FILE_DAYS = 400"),
    ("a file there is asked for again", WHOLE, "                key = f\"{link['course'] or _id(course['id'])}/{link['file']}\"", "                key = \"never there\""),
    # ---- Canvas through the browser
    ("the browser way needs no yes", ALL, "AGREE_FIRST", "AGREE_FIRST_NEVER") if False else ("the browser way is not said to break the rules", CANVAS, "Canvas's rules don't allow", "Canvas's rules allow"),
    ("the calendar link is forgotten", CANVAS, 'holds=("link",)', "holds=()"),
    ("the token way is gone", CANVAS, '        Way(TOKEN, "Access token"', '        Way("token2", "Access token"'),
    # ---- the page
    ("an answer lands under the first question", "coursework.js", "const hit = left.findIndex(({ part }) => labelOf(part.part) === one.label);", "const hit = left.length ? 0 : -1;"),
    ("a part that is no question's is dropped", "coursework.js", "    return [...rows, ...left.map(({ part, at }) => partRow(version, part, at, can))];", "    return rows;"),
    ("the Writer is not told the question numbers", "store.js", "questions", "questions_never") if False else ("a formula is trusted", "coursework.js", "trust: false", "trust: true"),
    ("hidden words are not shown", "coursework.js", "const hidden = read.hidden.length ? el(", "const hidden = false && read.hidden.length ? el("),
    ("a file that failed has no try again", "coursework.js", 'file.state === "failed" ? button("btn small", "Try again"', 'file.state === "never" ? button("btn small", "Try again"'),
    ("the form connects the browser way with no sheet", "connections.js", "          if (chosen.consent) { consentSheet(one, chosen); return undefined; }  // its sheet opens, and this form closes under it\n", ""),
    ("the sheet connects with the box unticked", "connections.js", '          if (!tick.checked) { said.textContent = "Tick the box first: nothing opens until you have."; said.hidden = false; return false; }\n', ""),
    ("the card shows no steps", "connections.js", "    const steps = !read || helper.old ? el(", "    const steps = false ? el("),
]
TESTS = ["tests/test_browser_helper.py", "tests/test_course_reader.py", "tests/test_workspace_reader.py", "tests/test_connections.py"]
if os.environ.get("NOIR_ONLY"):  # only these, by their labels: to plant again the ones a first play missed
    FAULTS = [fault for fault in FAULTS if fault[0] in os.environ["NOIR_ONLY"].split("|")]
env = dict(os.environ, LOCALAPPDATA=os.environ.get("LOCALAPPDATA", ""), PYTHONIOENCODING="utf-8")
place = lambda name: name if "/" in name else WEB + name
names = sorted({place(name) for _, name, _, _ in FAULTS})
kept = {name: io.open(name, encoding="utf-8", newline="").read() for name in names}
digest = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()
caught, missed, bad, lines = 0, [], [], []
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
