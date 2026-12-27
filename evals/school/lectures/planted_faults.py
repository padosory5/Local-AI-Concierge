"""Faults planted one at a time in what was built on 24 December 2026 for a term's lectures read Panopto's own way: which folder is
a course's, the one yes for every course, what is listed and fetched and what is news, the course's page, notes of one lecture, Home,
the card and the form. A fault no test catches is a gap in the tests.

    python evals/school/lectures/planted_faults.py [log]        # from the repository's top; prints what was caught
    NOIR_DRY=1 python evals/school/lectures/planted_faults.py   # only whether each line is there once; nothing is run
    NOIR_ONLY="a label|another" python evals/school/lectures/planted_faults.py [log]

The repository itself is never changed: each fault is planted in one of a few copies in a temporary folder, which take turns."""
import io
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
WEB = "concierge/ui/workspace/web/"
ALL, FIND, PAN, TERMS, WHOLE, SKILLS, BRIDGE = "concierge/connections/__init__.py", "concierge/connections/finding.py", "concierge/connections/panopto.py", "concierge/connections/terms.py", "concierge/connections/canvas_whole.py", "concierge/skills/__init__.py", "concierge/ui/workspace/__init__.py"
PAGE, STORE, CARDS, COURSE, SPACES, HOME, READS = WEB + "lectures.js", WEB + "store.js", WEB + "connections.js", WEB + "coursework.js", WEB + "courses.js", WEB + "pages.js", WEB + "reading.js"
ENGINE, DRAWN = "tests/test_lectures.py", "tests/test_workspace_lectures.py"
TESTS = {ALL: [ENGINE, DRAWN, "tests/test_coursework.py"], FIND: [ENGINE], PAN: [ENGINE, "tests/test_coursework.py"], TERMS: [ENGINE, "tests/test_terms.py"], WHOLE: [ENGINE], SKILLS: [DRAWN, "tests/test_skills.py", "tests/test_skills_made.py"], BRIDGE: [ENGINE],
         PAGE: [DRAWN, "tests/test_workspace_coursework.py"], STORE: [DRAWN], CARDS: [DRAWN, "tests/test_workspace_panopto.py"], COURSE: [DRAWN, "tests/test_workspace_reader.py"], SPACES: [DRAWN], HOME: [DRAWN], READS: [DRAWN]}
WORKERS = 8
FAULTS = [
    # ---- which folder is a course's
    ("another term's folder is a course's", FIND, "    if says and mine and says != mine:\n        return None\n", ""),
    ("the folder above says no term", FIND, " or terms.said(group.get(\"parent\") or \"\")", ""),
    ("a code inside a longer one is found", FIND, "            if said == wanted:", "            if said.startswith(wanted):"),
    ("another section's folder is a course's", FIND, "            return None  # another section's", "            return bool(says and mine), 2"),
    ("a section the course doesn't name is taken by itself", FIND, "            return {\"found\": used[0]} if close != 1 else {\"choices\": used}", "            return {\"found\": used[0]}"),
    ("a course with no section takes a section's folder as its own", FIND, "            return bool(says and mine), 1  # the course", "            return bool(says and mine), 3  # the course"),
    ("a folder with more in its name is as close", FIND, "        return bool(says and mine), 3 if others else 4", "        return bool(says and mine), 4"),
    ("a short title names a course", FIND, "    if len(title) >= A_TITLE and \" \" in title and \" \".join(runs) == title:", "    if title and \" \".join(runs) == title:"),
    ("a title inside a longer name is enough", FIND, "\" \".join(runs) == title:", "title in \" \".join(runs):"),
    ("a place is asked for a title too short to name anything", FIND, "title if len(title) >= A_TITLE and \" \" in title else \"\"]", "title]"),
    ("a folder that says no term beats one that does", FIND, "    among = said or [", "    among = [(close, group) for (says, close), group in fitting] or ["),
    ("last year's folder with no term said is taken", FIND, "        if said and len(mine) == 1 and close >= 2:", "        if len(mine) == 1 and close >= 2:"),
    ("a title alone takes a folder unread", FIND, "and close >= 2:", "and close >= 0:"),
    ("the first of several is taken", FIND, "        if used:\n            return {\"choices\": used}\n", "        if used:\n            return {\"found\": used[0]}\n"),
    ("a term's lectures begin on its first day", FIND, "begins - timedelta(days=BEFORE_DAYS) if begins", "begins if begins"),
    ("with no term known every year's lectures are this one's", FIND, "now - timedelta(days=RECENT_DAYS)", "now - timedelta(days=3650)"),
    ("the longest look is without end", FIND, "[:MAX_LOOKED]", "", ),
    # ---- terms said in a name
    ("a term's name is read for a section", TERMS, "        text = words.sub(\" \", text)\n", "        pass\n"),
    ("a term begins when its courses open", TERMS, "    if first:\n        return first\n    found", "    if first or start:\n        return first or _when(start)\n    found"),
    # ---- Panopto's own ways
    ("the folder is sorted by a word Panopto hasn't", PAN, "{\"sortField\": \"CreatedDate\", \"sortOrder\": \"Desc\", \"pageNumber\": page}, refused=FOLDER_NOT_LISTED", "{\"sortField\": \"Date\", \"sortOrder\": \"Desc\", \"pageNumber\": page}, refused=FOLDER_NOT_LISTED"),
    ("folders inside a folder are passed by", PAN, "        for one in _below(reach, group):", "        for one in []:"),
    ("folders students hand in to are read", PAN, " and not NOT_LECTURES.search(str(row.get(\"Name\") or \"\"))]", "]"),
    ("a lecture in two folders is listed twice", PAN, "            if one[\"id\"] not in seen:\n", "            if True:\n"),
    ("a folder's lectures come in no order", PAN, "        found.sort(key=lambda one: one[\"when\"], reverse=True)\n", ""),
    ("the folder above is not told", PAN, "\"parent\": \" \".join(str(above.get(\"Name\") or \"\").split())[:MAX_NAME]", "\"parent\": \"\""),
    ("nothing is asked with no words", PAN, "    if not words:\n        return []\n    told = _api(reach, \"/folders/search\"", "    told = _api(reach, \"/folders/search\""),
    # ---- what a reading says of the courses, and of where the recordings are
    ("a course that is over is looked for", WHOLE, "if course_name(course) and course.get(\"skipped\") != PAST]\n", "if course_name(course)]\n"),
    ("a past course's links say where the recordings are", WHOLE, "        if course.get(\"skipped\") != PAST:\n            found.update", "        if True:\n            found.update"),
    ("the place's own help pages are the school's", ALL, " and not (place.not_site and re.fullmatch(place.not_site, host))", ""),
    ("any site linked to is the school's", ALL, "re.fullmatch(place.site, host)", "re.search(\"panopto\", host)"),
    # ---- the one yes
    ("a place connected earlier finds with no yes", ALL, "if one.get(\"finds\") and not one.get(\"error\")", "if not one.get(\"error\")"),
    ("every place is searched whether the user said yes", ALL, "for name, one in self._state.items() if one.get(\"finds\") and any(", "for name, one in self._state.items() if any("),
    ("a course the user stopped is found again", ALL, "            if one.get(\"finds\"):  # stopped by the user", "            if False:  # stopped by the user"),
    ("asking for all again leaves the stopped out", ALL, "                one[\"finds\"] = True\n                one.pop(\"skip\", None)\n", "                one[\"finds\"] = True\n"),
    ("ending it forgets what the user chose", ALL, "for ckey, told in (one.get(\"follows\") or {}).items() if not told.get(\"auto\")}", "for ckey, told in (one.get(\"follows\") or {}).items() if False}"),
    ("ending it keeps what Noir found", ALL, "for ckey, told in (one.get(\"follows\") or {}).items() if not told.get(\"auto\")}", "for ckey, told in (one.get(\"follows\") or {}).items()}"),
    ("a course chosen by hand stays asked about", ALL, "        (one.get(\"looked\") or {}).pop(ckey, None)\n        if not one.get(\"looked\"):", "        if not one.get(\"looked\"):"),
    ("a course of a term that is over is studied", ALL, "or (term and terms.key_of(term) in gone):", "or False:"),
    ("a course whose term is over is looked in", ALL, " and not self._over(told, gone)]\n        return todo", "]\n        return todo"),
    ("an empty folder found is settled", ALL, "bool(told) and (not told.get(\"auto\") or bool(told[\"got\"] or told.get(\"rows\")))", "bool(told)"),
    ("a search that is refused stops everything", ALL, "                    except NothingThere:\n                        pass  # this account", "                    except KeyError:\n                        pass  # this account"),
    ("what was watched is not looked among", ALL, "                        groups += [group for group in seen if group[\"id\"] not in {each[\"id\"] for each in groups}]\n", ""),
    ("every name is asked though one fits", ALL, "                            if any(finding.fit(course, group) for group in groups):\n                                break\n", ""),
    ("trouble finding is not said", ALL, "                    one[\"find_error\"] = problem\n", "                    one[\"find_error\"] = \"\"\n"),
    ("trouble finding goes on to the next course", ALL, "                    problem = got.get(\"why\") or \"\"\n                    break\n                with self._lock:\n                    one, ckey", "                    problem = got.get(\"why\") or \"\"\n                    continue\n                with self._lock:\n                    one, ckey"),
    ("the choices are not kept", ALL, "for each in got.get(\"choices\", [])]", "for each in []]"),
    ("what is found goes in though it was disconnected", ALL, "                    if not one or one.get(\"since\") != since or not one.get(\"finds\")", "                    if not one"),
    ("a course just seen waits for hours", ALL, "        self._look_for_new()\n        return self.listing()", "        return self.listing()"),
    ("one looked for is asked again at every reading", ALL, "course_key(course[\"name\"]) not in (one.get(\"looked\") or {}) and ", ""),
    # ---- what is listed, and what is news
    ("a folder used every year gives them all", ALL, "            if told.get(\"from\"):  # a folder", "            if False:  # a folder"),
    ("a lecture with no day is left out", ALL, "if not each.get(\"when\") or each[\"when\"] >= told[\"from\"]]", "if each.get(\"when\") and each[\"when\"] >= told[\"from\"]]"),
    ("everything at the first look is news", ALL, "                first = not told[\"checked\"] or partly", "                first = partly"),
    ("one watched since is news", ALL, "not told[\"checked\"] or partly or", "not told[\"checked\"] or"),
    ("an earlier build's list is all news", ALL, " or (bool(told[\"got\"]) and not told[\"rows\"])\n", "\n"),
    ("a lecture is news at every look", ALL, "told[\"rows\"][each[\"id\"]][\"seen\"] if each[\"id\"] in told[\"rows\"] else ", ""),
    ("one taken down is lost with its words", ALL, "{ident: line for ident, line in told[\"rows\"].items() if ident in told[\"got\"]}", "{}"),
    ("one taken down with no words stays", ALL, "{ident: line for ident, line in told[\"rows\"].items() if ident in told[\"got\"]}", "told[\"rows\"]"),
    ("the oldest are listed first", ALL, "sorted(lines, key=lambda line: (line[\"at\"], line[\"name\"]), reverse=True)", "sorted(lines, key=lambda line: (line[\"at\"], line[\"name\"]))"),
    ("one with no captions is said to wait", ALL, "\"none\" if ident in held[\"none\"] else \"waiting\"", "\"waiting\""),
    ("a file that is gone is handed over", ALL, " if path.is_file() else {\"ok\": False, \"why\": FILE_GONE.format(name=line[\"name\"])}", ""),
    # ---- the window's calls, and the skill
    ("the window's no is a yes", BRIDGE, "self._places().find(key, bool(on))", "self._places().find(key, True)"),
    ("a skill for lectures is one for what is due", SKILLS, "starts=next((one for one in STARTS if _line(extra.get(\"noir-starts\"), 20).lower() == one), \"\"))", "starts=STARTS_DUE if extra.get(\"noir-starts\") else \"\")"),
    ("a copy of a skill forgets where it is used", SKILLS, "starts=next((one for one in STARTS if told.get(\"starts\") == one), \"\"))", "starts=\"\")"),
    # ---- into the Space
    ("the folder comes back once taken out", PAGE, "        if (!space || (space.fed || []).includes(place.key)) continue;", "        if (!space) continue;"),
    ("the folder goes to every agent", PAGE, "    if (reader && !store.access", "    for (const one of store.members(space.id)) store.grant(held.id, one.id);\n    if (reader && !store.access"),
    ("the folder goes to nobody", PAGE, " store.grant(held.id, reader.id);", ""),
    ("the folder is put in again at every listing", PAGE, "    const held = store.resourcesIn(space.id).find((one) => one.kind === \"folder\" && one.where === folder)\n      || store", "    const held = store"),
    ("a Space made later gets nothing", SPACES, "    connections().fill();", "    //"),
    ("a folder found goes into no Space", CARDS, "    fill();\n", ""),
    # ---- the choosing
    ("one of several is ticked for the user", PAGE, "!unsure && Boolean(key)", "Boolean(key)"),
    ("nothing ticked is taken for a choice", PAGE, "        if (!picks.length) { toast(\"Tick at least one.\"); return false; }\n", ""),
    ("the place is not told which course", PAGE, "api().place_groups(place.key, course)", "api().place_groups(place.key)"),
    ("ending it is not asked about", PAGE, "    if (!on && !(await confirm(", "    if (false && !(await confirm("),
    ("stopping one is not asked about", PAGE, "    if (!(await confirm({ title: `Stop reading ${course}'s lectures?`", "    if (false && !(await confirm({ title: `Stop reading ${course}'s lectures?`"),
    # ---- notes
    ("a second press starts another", PAGE, "    if (making) return;\n", ""),
    ("the app's skill beats the user's own", PAGE, "all.find((each) => each.starts === \"lecture\" && !each.shipped) || ", ""),
    ("a plan is not asked about", PAGE, "      if (runs.plan && !(await confirm", "      if (false && !(await confirm"),
    ("a busy writer is given it before a free one", PAGE, "writers(space).find((each) => !busy(each)) || ", ""),
    ("notes that wait are not in the colour of what needs the user", PAGE, "version.state === \"review\" ? \" ready\" : \"\"", "\"\""),
    ("notes cut short are said to be ready", PAGE, "version.state === \"incomplete\" ? \"Read what it got\" : \"Read the notes\"", "\"Read the notes\""),
    ("the newest version is opened though another waits", PAGE, "(store.inReview(task.id) || store.artifactsOf(task.id)[0])", "store.artifactsOf(task.id)[0]"),
    ("notes are offered while they are being made", PAGE, "    if (run) return button", "    if (false) return button"),
    ("a start refused leaves its task", STORE, "        if (isNew) { state.assignments = state.assignments.filter((each) => each.task !== made.id); state.attachments = state.attachments.filter((each) => each.task !== made.id); state.tasks = state.tasks.filter((item) => item !== made); }\n        if (mine)", "        if (mine)"),
    ("a start refused leaves the file allowed", STORE, "        if (mine) tie.resources = tie.resources.filter((id) => id !== piece.id);\n        if (newPiece)", "        if (newPiece)"),
    ("a start refused leaves the file", STORE, "        if (newPiece) state.resources = state.resources.filter((one) => one !== piece);\n", ""),
    ("a try that failed is another task", STORE, "    let made = before && before.space === spaceId && !artifactsOf(before.id).length ? before : null;", "    let made = null;"),
    ("the lecture is not read whole", STORE, "brief: skill.ask, skill, lecture", "brief: skill.ask, lecture"),
    ("notes don't say which lecture they are of", STORE, "      ...(lecture && lecture.id ? {", "      ...(false ? {"),
    # ---- the page
    ("they are asked for at every draw", PAGE, "    if (!kept[at] || kept[at].mark !== mark) {", "    if (true) {"),
    ("they are never asked for again", PAGE, "    if (!kept[at] || kept[at].mark !== mark) {", "    if (!kept[at]) {"),
    ("every lecture is drawn at once", PAGE, "(all || []).slice(0, open ? undefined : SHOWN)", "(all || [])"),
    ("yesterday is told by the hours", PAGE, "Math.round((start(today) - start(when)) / 86400000)", "Math.floor((today - when) / 86400000)"),
    ("two folders that fit are said to be none", PAGE, "    if (looked && looked.choices.length) {", "    if (false) {"),
    ("the finding under way is not said", PAGE, "    if (state.finding && !looked) return", "    if (false) return"),
    ("the lectures come last though they are there", COURSE, "      ...(lectures().here(told) ? its : []),", "      ...[],"),
    ("the way to connect comes first", COURSE, "      ...(lectures().here(told) ? [] : its),", "      ...[],"),
    ("a course's page opens on another course", COURSE, "name: mine[0] ? mine[0].course : one.name }", "name: told.due.items[0].course }"),
    ("an assignment looks chosen beside a course's page", COURSE, "item.id === chosen && !course ? \" on\" : \"\"", "item.id === chosen ? \" on\" : \"\""),
    ("notes are set beside the lecture as a rewrite", READS, " && !(task.skill && task.skill.reads)", ""),
    # ---- Home, the card and the form
    ("news lasts for ever", PAGE, "Date.parse(each.seen) >= since.getTime()", "true"),
    ("every new lecture is a line on Home", PAGE, "fresh.slice(0, NEWS_SHOWN)", "fresh"),
    ("Home doesn't say a lecture was recorded", CARDS, ", ...window.noir.lectures.news(told, now)];", "];"),
    ("a sign-in that is over needs nobody", CARDS, " + window.noir.lectures.waiting(told).length", ""),
    ("Home counts the places by itself", HOME, "waiting.length + connections().wants()", "waiting.length"),
    ("Home has no way to sign in again", CARDS, "      ...(course ? [] : window.noir.lectures.waiting(told).map(", "      ...(true ? [] : window.noir.lectures.waiting(told).map("),
    ("a course's own list says it too", CARDS, "      ...(course ? [] : window.noir.lectures.waiting(told).map(", "      ...(window.noir.lectures.waiting(told).map("),
    ("the card lists no course", CARDS, "...signing(one), ...kept,", "...signing(one),"),
    ("signed out, the card still offers to look", PAGE, "      state.out ? null : el(\"div\", \"settings-actions\", again,", "      el(\"div\", \"settings-actions\", again,"),
    ("the address found is not filled in", CARDS, " || (found ? found.host : \"\")", ""),
    ("the address found is not said to be found", CARDS, "found ? `Found in your ${found.from} courses. ${setting.where}` : setting.where", "setting.where"),
    ("the form doesn't say what pressing it also does", CARDS, "one.gives && one.gives.finds && !chosen.consent ?", "false ?"),
    ("the steps have no numbers", CARDS, "numbered(setting.before)", "setting.before"),
]


def planted(text: str, old: str, new: str) -> str | None:
    """The file with the fault in it, whatever its line ends; nothing where its line isn't there once."""
    if not old:
        return text
    for ends in ("\n", "\r\n"):
        was = old.replace("\n", ends)
        if text.count(was) == 1:
            return text.replace(was, new.replace("\n", ends))
    return None


def main() -> None:
    only = [one for one in os.environ.get("NOIR_ONLY", "").split("|") if one]
    # With them, each group of tests on a copy with nothing planted: caught there, a copy is broken and nothing else said here counts.
    clean = [(f"nothing planted: {Path(name).name}", name, "", "") for name in TESTS if not only]
    faults = clean + [one for one in FAULTS if not only or one[0] in only]
    texts = {name: io.open(name, encoding="utf-8", newline="").read() for name in {one[1] for one in faults}}
    missing = [one[0] for one in faults if planted(texts[one[1]], one[2], one[3]) is None]
    print(f"{len(faults)} faults, {len(missing)} whose line isn't there once: {missing}")
    if missing or os.environ.get("NOIR_DRY"):
        return
    log = open(sys.argv[1], "w", encoding="utf-8") if len(sys.argv) > 1 else None
    top, began = Path(tempfile.mkdtemp(prefix="noir-faults-")), time.time()
    waiting, missed, lock = queue.Queue(), [], threading.Lock()
    for one in faults:
        waiting.put(one)

    def work(number: int) -> None:
        mine = top / str(number)
        for name in ("concierge", "tests", "evals/school/plan-compare"):
            shutil.copytree(name, mine / name, ignore=shutil.ignore_patterns("__pycache__", "*.png", "runs", "pack", "grades"))
        home = mine / "home"
        home.mkdir()
        while True:
            try:
                label, name, old, new = waiting.get_nowait()
            except queue.Empty:
                return
            file = mine / name
            with io.open(file, "w", encoding="utf-8", newline="") as out:
                out.write(planted(texts[name], old, new))
            done = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *TESTS[name]], cwd=mine, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  env={**os.environ, "LOCALAPPDATA": str(home), "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(mine)})
            with io.open(file, "w", encoding="utf-8", newline="") as out:
                out.write(texts[name])
            how = next((line for line in done.stdout.splitlines() if line.startswith(("FAILED", "ERROR"))), done.stdout.strip().splitlines()[-1] if done.stdout.strip() else done.stderr[-200:])
            line = f"{'caught' if done.returncode else 'MISSED'}  {label}  ({how[:150]})"
            with lock:
                if not done.returncode:
                    missed.append(label)
                print(line, flush=True)
                if log:
                    log.write(line + "\n")
                    log.flush()

    try:
        workers = [threading.Thread(target=work, args=(number,)) for number in range(min(WORKERS, len(faults)))]
        for one in workers:
            one.start()
        for one in workers:
            one.join()
    finally:
        shutil.rmtree(top, ignore_errors=True)
    broken = [one[0] for one in clean if one[0] not in missed]
    real = [label for label in missed if not label.startswith("nothing planted")]
    said = f"{len(faults) - len(clean) - len(real)} of {len(faults) - len(clean)} caught in {time.time() - began:.0f} s; missed: {real}" + (f"; COPIES BROKEN: {broken}" if broken else "")
    print(said)
    if log:
        log.write(said + "\n")


if __name__ == "__main__":
    main()
