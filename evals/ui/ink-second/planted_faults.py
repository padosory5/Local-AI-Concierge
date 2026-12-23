"""Faults planted one at a time in the second pass at the Ink look (22 December 2026): Settings' own pages as words
across its top, Workspace in the side list, a score kept beside a graded thing, a course's standing, Home's side,
the Assignments list and its tabs, and Workflow as a list of jobs with one open. Each is run against the tests of
the window and of the connections: a fault no test catches is a gap in the tests.

    python evals/ui/ink-second/planted_faults.py        # from the repository's top; prints what was caught

Every file is put back as it was whatever happens, and checked to be."""
import hashlib, io, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
WEB = "concierge/ui/workspace/web/"
ENGINE = "concierge/connections/"
PAGE_TESTS = ["tests/test_workspace_shell.py", "tests/test_workspace_due.py", "tests/test_workspace_coursework.py", "tests/test_workspace_drafts.py", "tests/test_workspace_gradescope.py",
              "tests/test_workspace_school.py", "tests/test_workspace_states.py"]
ENGINE_TESTS = ["tests/test_connections.py", "tests/test_coursework.py", "tests/test_gradescope_check.py", "tests/test_due_together.py"]
FAULTS = [
    # the shell
    ("Workspace is no tab", WEB + "app.js", '["spaces", "Workspace"], ', ""),
    ("History is not across the top", WEB + "app.js", '["activity", "History"], ', ""),
    ("the row of words is drawn on every page", WEB + "app.js", "    if (!SETTINGS.some(([key]) => key === name)) return null;\n    return el(\"div\", \"tabs\"", "    return el(\"div\", \"tabs\""),
    ("the open word is not lit", WEB + "app.js", 'button(`tab${key === name ? " on" : ""}`', 'button(`tab${false ? " on" : ""}`'),
    ("a word of the row leads to Settings", WEB + "app.js", "label, () => go(key), key === name ? label", 'label, () => go("settings"), key === name ? label'),
    ("a way back is drawn on Settings' own pages", WEB + "app.js", "if (NAV.some(([key]) => key === name) || SETTINGS.some(([key]) => key === name)) return null;", "if (NAV.some(([key]) => key === name)) return null;"),
    ("a Space is under Settings again", WEB + "app.js", 'space: "spaces", workflows: "spaces"', 'space: "settings", workflows: "settings"'),
    # Home
    ("the week's sentence is not said", WEB + "pages.js", 'week ? el("p", "h-week", week.text) : null,', "null,"),
    ("Home has no side", WEB + "pages.js", "const side = connections().homeSide();", "const side = null;"),
    ("a row says nothing of a draft", WEB + "connections.js", "const made = noirWord(item);", 'const made = "";'),
    ("a draft being written is said to be ready", WEB + "connections.js", 'store.runOf(task.id) ? "Being drafted" : store.inReview(task.id) ? "Draft ready"', 'store.runOf(task.id) ? "Draft ready" : store.inReview(task.id) ? "Draft ready"'),
    ("a checked draft says nothing", WEB + "connections.js", 'task.status === "completed" ? "Draft checked" : ""', '""'),
    ("a row shows no score", WEB + "connections.js", 'item.graded && item.score ? el("span", "due-tag score", item.score) : null,', "null,"),
    ("a row opens nothing", WEB + "connections.js", 'if (!due.isEvent(item)) node.addEventListener("click"', 'if (false) node.addEventListener("click"'),
    ("the place tag is not marked as one", WEB + "connections.js", 'if (from) from.setAttribute("data-place", "1");', ""),
    ("nothing says the link tells no grade", WEB + "connections.js", "at.cant.length ? el(\"p\", \"side-fine\", `${at.cant.join", "false ? el(\"p\", \"side-fine\", `${at.cant.join"),
    ("a place that tells a standing is said not to", WEB + "connections.js", "!one.beside && !stands.some((each) => each.source === one.key)", "!one.beside"),
    ("an ungraded thing's score is listed", WEB + "connections.js", "filter((item) => item.graded && item.score && !item.hidden)", "filter((item) => item.score && !item.hidden || item.graded)"),
    ("the oldest scores first", WEB + "connections.js", "(Date.parse(b.posted || \"\") || 0) - (Date.parse(a.posted || \"\") || 0)", "(Date.parse(a.posted || \"\") || 0) - (Date.parse(b.posted || \"\") || 0)"),
    ("a standing with no percent sign", WEB + "connections.js", "one.score ? `${one.score}%` : \"\"", 'one.score || ""'),
    ("old grades are still news", WEB + "connections.js", "const graded = due.grades(told.due.items.filter((item) => !item.hidden), told.due.undated || [], now);", "const graded = [...told.due.items, ...(told.due.undated || [])].filter((item) => item.graded);"),
    ("a line of what is new opens nothing", WEB + "connections.js", "() => openThing(item), \"Open it on the Assignments page\");\n    const graded", "() => {}, \"Open it on the Assignments page\");\n    const graded"),
    # the Assignments page
    ("the draft's tab opens first with no draft", WEB + "coursework.js", 'tabOn[item.id] : made ? "draft" : "asks";', 'tabOn[item.id] : "draft";'),
    ("a draft does not open its tab", WEB + "coursework.js", 'tabOn[item.id] : made ? "draft" : "asks";', 'tabOn[item.id] : "asks";'),
    ("a pressed tab is forgotten", WEB + "coursework.js", "() => { tabOn[item.id] = key; app().render(); }", "() => { app().render(); }"),
    ("the list shows no score", WEB + "coursework.js", 'item.graded && item.score ? el("span", "cw-score", item.score) : el("span", "cw-when", shortWhen(item, now))', 'el("span", "cw-when", shortWhen(item, now))'),
    ("a passed thing is said by its weekday", WEB + "coursework.js", '    if (due.passed(item, now)) return due.dated(item).split(",")[0];\n', ""),
    ("a course's grade is another course's", WEB + "coursework.js", "store.courseKey(one.course) === store.courseKey(group.name)) || null;", "true) || null;"),
    ("a thing opened from Home keeps the old filter", WEB + "coursework.js", '    chosen = String(id || "");\n    filter = "all";', '    chosen = String(id || "");'),
    ("a thing opened from Home is not the one open", WEB + "coursework.js", '    chosen = String(id || "");\n    filter = "all";', '    filter = "all";'),
    # Workflow
    ("a job just started is not the one open", WEB + "ops.js", "    if (fresh) open = fresh.id;\n", ""),
    ("the job asked for is not shown", WEB + "ops.js", 'const show = (runId) => { open = String(runId || ""); };', "const show = (runId) => {};"),
    ("code's step wears a face", WEB + "ops.js", '    if (node.by === "code") return el("div", "node-who code", icon("code", 16));\n', ""),
    ("the user's own step wears a face", WEB + "ops.js", '    if (node.you) return el("div", "node-who you", "You");\n', ""),
    # the engine: a score, and a course's standing
    ("any text is kept as a score", ENGINE + "shape.py", '    if not found:\n        return ""\n    plain = lambda', '    if not found:\n        return str(text or "")\n    plain = lambda'),
    ("a score is kept on an ungraded thing", ENGINE + "shape.py", '    score = score_text(score) if graded else ""', "    score = score_text(score)"),
    ("a course that says neither a score nor a letter is listed", ENGINE + "shape.py", "        if score or grade:\n            lines.append", "        if True:\n            lines.append"),
    ("a teacher's enrollment is read as the student's", ENGINE + "canvas.py", 'str(one.get("type") or "").lower().startswith("student")', "True"),
    ("the standing is worked out to no decimal", ENGINE + "canvas.py", 'f"{score:.1f}" if known else ""', 'f"{score:.0f}" if known else ""'),
    ("a Gradescope score is not kept", ENGINE + "gradescope.py", None, None),
    ("the standing is not listed", ENGINE + "__init__.py", '"undated": undated, "standing": standing, "repeats"', '"undated": undated, "standing": [], "repeats"'),
]
env = dict(os.environ, PYTHONIOENCODING="utf-8")
if os.environ.get("ONLY"):  # some of them again, by their labels, split by "|"
    FAULTS = [one for one in FAULTS if one[0] in os.environ["ONLY"].split("|")]
read = lambda path: io.open(path, encoding="utf-8", newline="").read()
kept = {}
caught, missed, bad = 0, [], []


def find_lines():
    """The few faults whose line is easier found than quoted: each is one line of today's code, changed in one place."""
    scope = read(ENGINE + "gradescope.py").replace("\r\n", "\n")
    found = {}
    line = next((one for one in scope.split("\n") if "score=mark if isinstance(mark, str)" in one), None)
    found["a Gradescope score is not kept"] = (line, line.replace("score=mark if isinstance(mark, str) else \"\"", "score=\"\"")) if line else (None, None)
    return found


FOUND = find_lines()
try:
    for label, path, old, new in FAULTS:
        if old is None:
            old, new = FOUND[label]
        text = kept.setdefault(path, read(path))
        unix = text.replace("\r\n", "\n")
        if not old or new is None or unix.count(old) != 1:
            bad.append((label, unix.count(old) if old else "not found"))
            continue
        planted = unix.replace(old, new)
        io.open(path, "w", encoding="utf-8", newline="").write(planted.replace("\n", "\r\n") if "\r\n" in text else planted)
        tests = PAGE_TESTS if path.startswith(WEB) else ENGINE_TESTS + PAGE_TESTS[:4]
        done = subprocess.run([sys.executable, "-m", "pytest", *tests, "-p", "no:cacheprovider", "-q", "-x"], capture_output=True, text=True, encoding="utf-8", env=env)
        io.open(path, "w", encoding="utf-8", newline="").write(text)
        if done.returncode != 0:
            caught += 1
        else:
            missed.append(label)
        print(("caught " if done.returncode else "MISSED ") + label, flush=True)
finally:
    for path, text in kept.items():
        io.open(path, "w", encoding="utf-8", newline="").write(text)
same = all(hashlib.sha256(read(path).encode()).hexdigest() == hashlib.sha256(text.encode()).hexdigest() for path, text in kept.items())
print(f"{caught} of {len(FAULTS) - len(bad)} caught; files as they were: {same}")
for label in missed:
    print("MISSED:", label)
for label, n in bad:
    print("NOT PLANTED:", label, n)
