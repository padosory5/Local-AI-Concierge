"""A course the user hid, each line of it broken on purpose, one at a time: a fault no test notices has no test.

    python evals/school/hide-a-course/planted_faults.py [log] [again=LOG]      # from the repository's top; prints what was caught

It runs as evals/school/review-dec-26/planted_faults.py does: in copies in a temporary folder, never in the repository itself."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("review", HERE.parent / "review-dec-26" / "planted_faults.py")
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)
faults, tests = review.faults, review.tests
C, W = "concierge/connections/", "concierge/ui/workspace/web/"
NEW = tests("hiding")
H, I = C + "hiding.py", C + "__init__.py"
faults.TESTS = {name: NEW for name in (H, I, C + "canvas.py", C + "canvas_whole.py", C + "course_sites.py", "concierge/ui/workspace/__init__.py", W + "coursework.js", W + "connections.js", W + "rules.js")}

FAULTS = [
    # whose word it is, and what it holds
    (H, 'return row.get("past") or (terms.key_of', "return (terms.key_of"),
    (H, "[-MAX_HIDDEN:]", ""),
    (H, 'if words(key) and key], "when"', '], "when"'),
    (H, ' and isinstance(one.get("terms"), list)', ""),
    (H, 'one["when"] if words(one.get("when")) else ""', 'one["when"]'),
    (H, 'isinstance(one, dict) and words(one.get("course"))', 'isinstance(one, dict)'),
    (H, "(told if isinstance(told, list) else [])", "(told or [])"),
    (H, "    if not key:\n        return None\n", ""),
    (H, '_key(rule["course"]) == key and (', "("),
    (H, "not rule[\"terms\"] or term in", "term in"),
    (H, "or term in rule[\"terms\"] or", "or"),
    (H, "(not term and any(each not in gone for each in rule[\"terms\"]))", "not term"),
    (H, " or (not term and any(each not in gone for each in rule[\"terms\"]))", ""),
    (H, '[*due["items"], *due["undated"], *due["rest"], *due["standing"]]', '[*due["items"], *due["undated"], *due["rest"]]'),
    (H, 'and (row.get("past") or "") == past] if _key(course) else []', "] if _key(course) else []"),
    (H, " if _key(course) else []", ""),
    (H, ' - {""})', ")"),
    (H, "    if not rules:\n        return due\n", ""),
    (H, '"standing", "repeats", "hidden")}', '"standing")}'),
    (H, '("items", "undated", "rest", "standing"', '("items", "undated", "standing"'),
    (H, '**({"away": [away[at] for at in sorted(away)]} if away else {})', '"away": [away[at] for at in sorted(away)]'),
    (H, "    if not rules:\n        return told\n", ""),
    (H, '[one for one in told["offered"] if mine(one)]', 'told["offered"]'),
    (H, '[one for one in told["shut"] if mine(one)]', 'told["shut"]'),
    (H, '{**one, "things": [], "differs": []}', "one"),
    # where it is asked
    (I, 'self._marks["away"] = hiding.sound(marks.get("away"))', 'self._marks["away"] = marks.get("away") or []'),
    (I, '"dates", "gone", "away") or value}', '"dates", "gone") or value}'),
    (I, 'hiding.sites_without(self.sites_told(due), self._marks["away"], self._gone())', "self.sites_told(due)"),
    (I, 'hiding.without(due, self._marks["away"], self._gone())', 'hiding.without(due, self._marks["away"], set())'),
    (I, ' and not hiding.hides(self._marks["away"], item, set())', ""),
    (I, 'self._listed(name, one) if self._marks["away"] else one.get("items") or []', 'one.get("items") or []'),
    (I, 'if not self._apart(one["name"], one["term"])]', "]"),
    (I, ' and not self._apart(told["course"], told.get("term") or "")]', "]"),
    (I, '"fresh": [] if self._apart(told["course"], told.get("term") or "") else [', '"fresh": ['),
    (I, ", apart=self._apart)", ")"),
    (I, ' and not self._apart(item["course"], item.get("term") or "")}', "}"),
    (I, 'due = {item["paper"]: item for item in self._listed(place.key, one)', 'due = {item["paper"]: item for item in one["items"]'),
    (I, '"why": hiding.NOT_THERE,', '"why": NOT_LISTED,'),
    (I, "[rule for rule in rules if rule not in said]", "list(rules)"),
    (I, '== course_key(course) and (row.get("past") or "") == past]\n            said', "== course_key(course)]\n            said"),
    (I, '"when": moment(self._now())}][-hiding.MAX_HIDDEN:]', '"when": moment(self._now())}]'),
    (C + "canvas.py", "got, reach.apart)", "got)"),
    (C + "canvas_whole.py", 'apart(course_name(course), _text(course.get("term"), 60))', "apart(course_name(course))"),
    (C + "canvas_whole.py", "    for course in courses:\n        for _, one in _assignments(course):", "    for course in _courses(handed):\n        for _, one in _assignments(course):"),
    (C + "canvas_whole.py", "    for course in courses:\n        if course.get(\"skipped\") == PAST:", "    for course in _courses(handed):\n        if course.get(\"skipped\") == PAST:"),
    (C + "course_sites.py", 'if not asked and self._apart(one["course"]):', 'if self._apart(one["course"]):'),
    (C + "course_sites.py", 'if not asked and self._apart(one["course"]):', "if False:"),
    ("concierge/ui/workspace/__init__.py", "hide_course(course, past, bool(on))", "hide_course(course, past)"),
    # the page
    (W + "coursework.js", 'const away = filter === "all" ? (told', "const away = true ? (told"),
    (W + "coursework.js", '(told.due.away || []).filter((one) => (one.past || "") === quarter) : []', "(told.due.away || []) : []"),
    (W + "coursework.js", 'const empty = away.length && !all.length ? "You hid every course listed here." : ', "const empty = "),
    (W + "coursework.js", "places().hideCourse(one.course, one.past, false)", 'places().hideCourse(one.course, "", false)'),
    (W + "coursework.js", "places().hideCourse(one.course, one.past, false)", "places().hideCourse(one.course, one.past, true)"),
    (W + "coursework.js", 'el("p", "part-quiet", empty), ...hidden)', 'el("p", "part-quiet", empty))'),
    (W + "coursework.js", "...(awayOpen ? away.map(", "...(true ? away.map("),
    (W + "coursework.js", "if (todo && !(await confirm(", "if (!(await confirm("),
    (W + "coursework.js", "if (todo && !(await confirm(", "if (false && !(await confirm("),
    (W + "coursework.js", "if (!(await places().hideCourse(name, past, true))) return;", "await places().hideCourse(name, past, true);"),
    (W + "coursework.js", "places().hideCourse(name, past, true)", 'places().hideCourse(name, "", true)'),
    (W + "coursework.js", "if (course && store.courseKey(course.name) === store.courseKey(name)) course = null;", ""),
    (W + "coursework.js", '${todo === 1 ? "leaves" : "leave"}', "leave"),
    (W + "coursework.js", 'groupOf(item, now, over) === "todo").length;', "true).length;"),
    (W + "coursework.js", 'app().go("connections")) : null, toSpace, hider(told, now))', 'app().go("connections")) : null, toSpace)'),
    (W + "coursework.js", "in your browser\") : null, toSpace, hider(told, now));", "in your browser\") : null, toSpace);"),
    (W + "connections.js", 'if (about && about.course && isAway(about.course)) return true;', ""),
    (W + "connections.js", 'if (about && about.course && isAway(about.course)) return true;', "if (!about || isAway(about.course || \"\")) return true;"),
    (W + "connections.js", '(one.past || "") === past && store.courseKey(one.course)', "store.courseKey(one.course)"),
    (W + "connections.js", 'const done = await api().hide_course(name, past || "", on);\n    if (done && done.listing) take(done.listing);', 'const done = await api().hide_course(name, past || "", on);'),
    (W + "connections.js", 'const done = await api().hide_course(name, past || "", on);\n    if (done && done.listing) take(done.listing);\n    if (done && !done.ok && done.why) toast(done.why);', 'const done = await api().hide_course(name, past || "", on);\n    if (done && done.listing) take(done.listing);'),
    (W + "rules.js", "one.fresh && !window.noir.connections.isAway(one.course)", "one.fresh"),
    (W + "rules.js", "!window.noir.connections.isAway(row.course) && row.state", "row.state"),
]

if __name__ == "__main__":
    faults.FAULTS = [(review.label(at, file, now), file, now, was) for at, (file, now, was) in enumerate(FAULTS, 1)]
    again = next((one[len("again="):] for one in sys.argv[1:] if one.startswith("again=")), "")  # only those an earlier play's log says were missed
    if again:
        sys.argv = [one for one in sys.argv if not one.startswith("again=")]
        missed = {int(found) for found in review.re.findall(r"(?m)^MISSED\s+(\d{3}) ", Path(again).read_text(encoding="utf-8"))}
        faults.FAULTS = [one for at, one in enumerate(faults.FAULTS, 1) if at in missed]
        faults.TESTS = {name: these for name, these in faults.TESTS.items() if name in {one[1] for one in faults.FAULTS}}
    faults.WORKERS = 12
    faults.main()
