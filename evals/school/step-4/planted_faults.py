"""Faults planted one at a time in step 4's code, each of which the tests must catch (20 December 2026).

The repository's code and tests are copied to a temporary folder, and the faults are planted
in the copy: the working files are never touched. For each fault the tests of the connections,
the skills and the window's pages are run in the copy, and the file is put back as it was. A
fault no test fails on is a gap. What the first play found is in CLAUDE.md, with the count.
Run from the repository's root:

    python evals/school/step-4/planted_faults.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CV, CN, SH, SK, B = "concierge/connections/canvas.py", "concierge/connections/__init__.py", "concierge/connections/shape.py", "concierge/skills/__init__.py", "concierge/ui/workspace/__init__.py"
W = "concierge/ui/workspace/web/"
TESTS = ["tests/test_canvas_instructions.py", "tests/test_skills_made.py", "tests/test_skills.py", "tests/test_workspace_school.py", "tests/test_connections.py",
         "tests/test_panopto.py", "tests/test_workspace_due.py", "tests/test_workspace_panopto.py", "tests/test_workspace.py", "tests/test_workspace_keep.py",
         "tests/test_workspace_brief.py", "tests/test_workspace_states.py"]
FAULTS = [
    # Canvas: what it hands a task
    ("a quiz carries nowhere to read its instructions", CV, 'INSTRUCTED = {"assignment": "assignments", "quiz": "quizzes", "discussion_topic": "discussion_topics"}', 'INSTRUCTED = {"assignment": "assignments", "discussion_topic": "discussion_topics"}'),
    ("an item's ref is not checked", CV, 'ref=ref if REF.fullmatch(ref) else ""))', "ref=ref))"),
    ("a link for another site is read at the user's Canvas", CV, "    if parts.netloc.lower() != urlsplit(base).netloc.lower():\n        raise ConnectionProblem(ANOTHER_SITE.format(host=_host(base)))\n", ""),
    ("anything that looks like a path is taken for a thing", CV, "    found = IN_A_LINK.search(parts.path)\n    if not found:\n        raise ConnectionProblem(NOT_A_THING)\n    return found.groups()", '    found = IN_A_LINK.search(parts.path)\n    return found.groups() if found else ("1", "assignments", "1")'),
    ("the token is not sent for the instructions", CV, 'f"{base}/api/v1/courses/{course}/{kind}/{ident}", {"Authorization": f"Bearer {token}"}, missing=THING_GONE)', 'f"{base}/api/v1/courses/{course}/{kind}/{ident}", {}, missing=THING_GONE)'),
    ("a thing that is gone is said as a refused token", CV, 'f"{base}/api/v1/courses/{course}/{kind}/{ident}", {"Authorization": f"Bearer {token}"}, missing=THING_GONE)', 'f"{base}/api/v1/courses/{course}/{kind}/{ident}", {"Authorization": f"Bearer {token}"})'),
    ("a refused token is said as a thing that is gone", CV, "    if code == 404 and missing:", "    if code in (401, 404) and missing:"),
    ("scripts in the instructions are kept", CV, '    text = re.sub(r"(?is)<(script|style)\\b.*?</\\1>", " ", text)\n', ""),
    ("list items run together", CV, '    text = re.sub(r"(?i)<li\\b[^>]*>", "\\n- ", text)\n', ""),
    ("entities are left as written", CV, "    text = entities.unescape(re.sub(r\"<[^>]+>\", \" \", text))", "    text = re.sub(r\"<[^>]+>\", \" \", text)"),
    ("a discussion's message is not read", CV, 'words = _paragraphs(told.get("message") if kind == "discussion_topics" else told.get("description"))', 'words = _paragraphs(told.get("description"))'),
    ("a graded discussion's date is not read", CV, 'due, points = _said(told.get("due_at") or graded.get("due_at")), told.get("points_possible", graded.get("points_possible"))', 'due, points = _said(told.get("due_at")), told.get("points_possible")'),
    ("a thing with no instructions is handed over empty", CV, "    if not words:\n        raise ConnectionProblem(NO_INSTRUCTIONS.format(name=name))\n", ""),
    ("what is handed in is offered to pick", CV, 'if one.get("ref") and one["state"] not in (HANDED_IN, EXCUSED, DONE)][:LISTED]', 'if one.get("ref")][:LISTED]'),
    ("Canvas is declared to hand tasks nothing", CV, "    gives=GIVES, listed=listed, fetch=fetch,", ""),
    ("the calendar link is said to hand tasks something", CV, ', or read an assignment\'s instructions.", gives=False),', ', or read an assignment\'s instructions."),'),
    # Noir's connections: which ways give
    ("a way that gives nothing is told as giving", CN, '"gives": bool(one and gives and place.fetch and way and way.gives)', '"gives": bool(one and gives and place.fetch and way)'),
    ("a way that gives nothing is asked to give", CN, "            if not way or not way.gives:", "            if not way:"),
    ("an item's ref is dropped", SH, '**({"ref": str(ref)} if ref else {})', ""),
    # Skills made in the app
    ("Noir's own can be changed", SK, "        if ident in shipped and ident not in mine:\n            return {\"ok\": False, \"why\": NOT_YOURS}\n", ""),
    ("a folder outside the user's can be named", SK, '        if ident not in mine or not ID.fullmatch(ident):\n            return {"ok": False, "why": NOT_FOUND}', '        if not ident:\n            return {"ok": False, "why": NOT_FOUND}'),
    ("a new skill takes a shipped one's name", SK, "        taken = shipped | mine | {path.name for path in own.iterdir()} if own.is_dir() else shipped | mine", "        taken = mine"),
    ("a skill with no words is saved", SK, "    if not ask:\n        return {\"ok\": False, \"why\": NO_ASK}\n", ""),
    ("lists are kept when nothing is read whole", SK, '    for row in (told.get("gather") or [])[:MAX_GATHERS] if told.get("reads") else []:', '    for row in (told.get("gather") or [])[:MAX_GATHERS]:'),
    ("start on it's setting is lost", SK, '        extra["noir-starts"] = skill.starts\n', '        pass\n'),
    ("a skill is written in place, half there while it is", SK, "    draft = folder / (FILE_NAME + \".writing\")\n    draft.write_text(text, encoding=\"utf-8\", newline=\"\\n\")\n    os.replace(draft, folder / FILE_NAME)",
     "    (folder / FILE_NAME).write_text(text, encoding=\"utf-8\", newline=\"\\n\")\n    (folder / (FILE_NAME + \".writing\")).write_text(text, encoding=\"utf-8\")"),
    ("deleting takes the whole folder", SK, "        (folder / FILE_NAME).unlink()\n        if not any(folder.iterdir()):\n            folder.rmdir()", "        shutil.rmtree(folder)"),
    ("Noir's own can be deleted", SK, '    if not ID.fullmatch(ident) or read(folder) is None:', '    if not ID.fullmatch(ident) or (read(folder) is None and read(SHIPPED / ident) is None):'),
    ("an added skill brings its folder along", SK, "        _write(own / ident, text)\n    except OSError:\n        return {\"ok\": False, \"why\": NOT_WRITTEN.format(where=own)}\n    skill = read(own / ident)",
     "        shutil.copytree(folder, own / ident)\n    except OSError:\n        return {\"ok\": False, \"why\": NOT_WRITTEN.format(where=own)}\n    skill = read(own / ident)"),
    ("an added skill can take a shipped one's name", SK, "    if ident in {skill.id for skill in load(shipped_only=True)}:\n        return {\"ok\": False, \"why\": TAKEN_SHIPPED.format(id=ident)}\n", ""),
    ("an added skill writes over one the user has", SK, "    if (own / ident).exists():\n        return {\"ok\": False, \"why\": TAKEN.format(id=ident)}\n", ""),
    ("what was left behind is not said", SK, "    said = LEFT_BEHIND.format(", "    said = \"\" and LEFT_BEHIND.format("),
    ("a loose SKILL.md's neighbours are called left behind", SK, "if path.is_dir() or folder.name == ident else []", "if True else []"),
    ("a practice run saves skills", B, "        if not self._saved.kept:\n            return {\"ok\": False, \"why\": skills.PRACTICE}\n        return skills.save(told)", "        return skills.save(told)"),
    # The window's store
    ("a question is listed among the tasks", W + "store.js", 'state.tasks.filter((one) => one.space === spaceId && !one.question));', "state.tasks.filter((one) => one.space === spaceId));"),
    ("an answer is put up for review", W + "store.js", 'state: how === "finished" ? (what && what.question ? "answer" : "review") : "incomplete",', 'state: how === "finished" ? "review" : "incomplete",'),
    ("an answer is counted among the Space's outputs", W + "store.js", ' && one.state !== "answer").reverse();', ").reverse();"),
    ("a question is counted as a task", W + "store.js", "    const tasks = state.tasks.filter((one) => !one.question);  // a question answered is no task completed", "    const tasks = state.tasks;"),
    ("a question asks for attention", W + "store.js", "      if (one.question) continue;", "      if (false) continue;"),
    ("a question is given every folder of the Space", W + "store.js", "      for (const folder of one.folders) insert(", "      for (const folder of resourcesIn(spaceId).filter((item) => item.kind === \"folder\")) insert("),
    ("an agent that may not read the folder is asked", W + "store.js", "      .filter((one) => one.folders.length);", ";"),
    ("a question nobody could start is left behind", W + "store.js", "      quietly(() => { state.assignments = state.assignments.filter((tie) => tie.task !== made.id); state.attachments = state.attachments.filter((tie) => tie.task !== made.id); state.tasks = state.tasks.filter((item) => item !== made); });\n", ""),
    ("a deleted question leaves its answer", W + "store.js", "    if (one.question) state.artifacts = state.artifacts.filter((item) => item.task !== id);\n", ""),
    ("a Space's course is kept with no name", W + "store.js", "    if (!one.course || !String(one.course.name || \"\").trim()) delete one.course;", ""),
    ("a course's Space is found by its name in any place", W + "store.js", "one.course.name === name && (!one.course.source || !source || one.course.source === source)", "one.course.name === name"),
    # The window's pages
    ("the course sheet makes every course, ticked or not", W + "courses.js", "          const chosen = open.filter((one) => picked.get(one).on);", "          const chosen = open;"),
    ("a course Space's folder is given to every agent in it", W + "courses.js", "        if (reader) store.grant(kept.id, reader.id);", "        for (const one of all) store.grant(kept.id, one.id);"),
    ("a course Space's folder is not where results are kept", W + "courses.js", 'course: { source: course.source, name: course.name }, keeps: folder || "" });', "course: { source: course.source, name: course.name } });"),
    ("a course that has a Space is offered again", W + "courses.js", "  const missing = () => list().filter((one) => !one.space);", "  const missing = () => list();"),
    ("start on it opens in Home whatever the course", W + "courses.js", "    window.noir.brief.open({ space: where ? where.id : \"\",", "    window.noir.brief.open({ space: \"\","),
    ("start on it fetches nothing", W + "courses.js", 'what: item.ref || "", gives:', 'what: "", gives:'),
    ("start on it is offered on what is done", W + "connections.js", '        over ? null : button("btn small", "Start on it"', '        button("btn small", "Start on it"'),
    ("a course Space's Due shows every course", W + "connections.js", "    const all = course ? due.groups(told.due.items.filter(mine), Date.now()) : every;", "    const all = every;"),
    ("the Brief takes Noir's own skill over the user's", W + "brief.js", "offered.find((one) => one.starts === at.starts && !one.shipped) || offered.find((one) => one.starts === at.starts)", "offered.find((one) => one.starts === at.starts)"),
    ("the Brief chooses the first skill for what is due", W + "brief.js", "offered.find((one) => one.starts === at.starts && !one.shipped) || offered.find((one) => one.starts === at.starts) : null;", "offered[0] : null;"),
    ("choosing your own words drops what was written in", W + "brief.js", '  const written = (skill) => `${skill ? skill.ask : ""}\\n\\n${(at && at.written) || ""}`.trim();', '  const written = (skill) => `${skill ? skill.ask : ""}`.trim();'),
    ("a refused fetch is added all the same", W + "brief.js", "    if (!got || !got.ok) { mine.why = `Its instructions weren't read. ${(got && got.why) || \"That didn't work.\"}`; return draw(); }", "    if (!got || !got.ok) { mine.why = \"\"; return draw(); }"),
    ("a thing with no ref is fetched anyway", W + "brief.js", "    if (!what || !gives) {", "    if (false) {"),
    ("an answer shows no sentence it rests on", W + "asking.js", "      const sources = reading.sourcesOf(result).slice(0, 4).map(", "      const sources = [].map("),
    ("an empty question is asked", W + "asking.js", "    if (!words) return box.focus();", ""),
    ("a failed question is shown as answered", W + "asking.js", 'store.all("artifacts").find((one) => one.run === last.id && one.state === "answer")', 'store.all("artifacts").find((one) => one.task === task.id)'),
    ("a question is deleted with no question asked", W + "asking.js", "    if (!(await confirm({ title: \"Delete this question?\"", "    if (false && !(await confirm({ title: \"Delete this question?\""),
    ("Noir's own skills offer Edit", W + "skills.js", '    const actions = !keeps ? [] : one.shipped', '    const actions = !keeps ? [] : false'),
    ("a practice run offers to make skills", W + "skills.js", '        el("div", "page-actions", inApp && !practice ? button("btn", [icon("file", 14), "Add a skill file"]', '        el("div", "page-actions", inApp ? button("btn", [icon("file", 14), "Add a skill file"]'),
    ("a copy loses start on it's setting", W + "skills.js", "            starts: Boolean(start.starts), gather:", "            starts: false, gather:"),
    ("a skill is deleted with no question asked", W + "skills.js", "    if (!(await confirm({ title: `Delete ${one.name}?`", "    if (false && !(await confirm({ title: `Delete ${one.name}?`"),
    ("Edit Space can't untie a course", W + "forms.js", "          const tied = tie ? { source: tie.source, name: tie.name } : null;", "          const tied = tie ? { source: tie.source, name: tie.name } : undefined;"),
    ("Edit Space offers a course another Space has", W + "forms.js", "    const offered = courses.filter((one) => !one.space || (existing && one.space.id === existing.id) || (mine && keyOf(one) === keyOf(mine)));", "    const offered = courses;"),
    ("ask about it is offered for a folder nobody may read and gives it with no question", W + "review.js", "      if (!(await confirm({ title: \"Ask about it?\"", "      if (false && !(await confirm({ title: \"Ask about it?\""),
    # Found by the real window (20 Dec 2026): a question counted as its agent's task, current task and failure
    ("the due line puts the time beside the day", CV, '    return f"{local:%Y-%m-%d} at {local:%H:%M} (a {WEEKDAYS[local.weekday()]})"', '    return f"{WEEKDAYS[local.weekday()][:3]} {local.day} {local:%b} {local.year}, {local:%H:%M}"'),
    ("a question is counted as its agent's task", W + "store.js", "  const tasksOf = (agentId) => heldBy(agentId).filter((one) => !one.question);", "  const tasksOf = (agentId) => heldBy(agentId);"),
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
