"""The break and Ignore, each line of them broken on purpose, one at a time: a fault no test notices has no test.

    python evals/school/break-and-ignore/planted_faults.py [log] [again=LOG]      # from the repository's top; prints what was caught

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
NEW = tests("break_and_ignore")
faults.TESTS = {C + "terms.py": NEW + tests("terms", "grades"), C + "__init__.py": NEW + tests("terms", "due_together", "gradescope_check"), C + "canvas_whole.py": NEW + tests("terms"), C + "course_sites.py": tests("websites"), "concierge/notices.py": NEW + tests("notices"),
                "concierge/ui/workspace/__init__.py": NEW, W + "due.js": NEW + tests("workspace_due"), W + "connections.js": NEW + tests("workspace_due", "workspace_coursework"), W + "coursework.js": NEW + tests("workspace_reader", "workspace_coursework"),
                W + "pages.js": NEW, W + "handing.js": NEW + tests("workspace_handing")}

FAULTS = [
    # when a term is over
    (C + "terms.py", "    if over and closed:\n        return True\n", ""),
    (C + "terms.py", "    if term.get(\"soon\"):\n        return False\n", ""),
    (C + "terms.py", "    if over or closed:\n        return True\n", "    if over:\n        return True\n"),
    (C + "terms.py", "    if over or closed:\n        return True\n", "    if closed:\n        return True\n"),
    (C + "terms.py", "bool(said) and not end and not", "bool(said) and not"),
    (C + "terms.py", "and not term.get(\"lately\") and", "and"),
    (C + "terms.py", "> (said[1], *ENDS[said[0][0]])", ">= (said[1], *ENDS[said[0][0]])"),
    (C + "terms.py", "        return _begun(term, now, terms or ()) and ended(term, now)\n", "        return False\n"),
    (C + "terms.py", "        row[\"current\"] = row[\"current\"] and not row[\"past\"]\n", "        pass\n"),
    (C + "terms.py", "            if term.get(\"closed\"):\n                kept[\"closed\"] = True\n", ""),
    (C + "terms.py", "    if over is None:\n        return None\n    after = min(", "    if over is None:\n        return None\n    after = max("),
    (C + "terms.py", "\"begins\": _stamp(_dates(after)[0])}", "\"begins\": after[\"start\"]}"),
    (C + "canvas_whole.py", "if term and not (course.get(\"over\") is True or course.get(\"skipped\") == PAST):", "if term and not course.get(\"over\") is True:"),
    (C + "canvas_whole.py", "if term and not (course.get(\"over\") is True or course.get(\"skipped\") == PAST):", "if term and not course.get(\"skipped\") == PAST:"),
    (C + "canvas_whole.py", "going.add(terms.key_of(term[\"name\"]))", "going.add(term[\"name\"])"),
    (C + "canvas_whole.py", "    if not score and not grade and course.get(\"skipped\") != PAST:\n", "    if not score and not grade and not over:\n"),
    # the listing
    (C + "__init__.py", "term = (item.get(\"term\") or of_course.get(item.get(\"own\") or \"\"))", "term = item.get(\"term\")"),
    (C + "__init__.py", "if day <= ahead and item.get(\"state\") not in SETTLED and", "if item.get(\"state\") not in SETTLED and"),
    (C + "__init__.py", "if day <= ahead and item.get(\"state\") not in SETTLED and", "if day <= ahead and"),
    (C + "__init__.py", "any(item.get(\"id\") in self._marks[name] for name in (\"done\", \"ignored\")):\n                        soon", "any(item.get(\"id\") in self._marks[name] for name in (\"done\",)):\n                        soon"),
    (C + "__init__.py", "                elif day >= back:\n                    lately.add(key)\n", ""),
    (C + "__init__.py", "or item.get(\"kind\") == \"event\":\n                    continue\n                key, day", "or item.get(\"kind\") == \"x\":\n                    continue\n                key, day"),
    (C + "__init__.py", "        if between:\n            return self._now().astimezone().date().isoformat(), between[\"over\"][\"key\"]\n", ""),
    (C + "__init__.py", "        return (first.date().isoformat(), before[\"key\"]) if first and before else None\n", "        return None\n"),
    (C + "__init__.py", "_day(item) < by_day[0] else \"\"", "_day(item) <= by_day[0] else \"\""),
    (C + "__init__.py", "**({\"closed\": True} if one.get(\"closed\") is True else {})} for one in told", "} for one in told"),
    (C + "__init__.py", "or (between[\"over\"][\"key\"] if between and not line.get(\"term\") else \"\")", ""),
    (C + "__init__.py", ", **({\"between\": between} if between else {})}", ", \"between\": between}"),
    (C + "__init__.py", "Counter(one.get(\"past\") or terms.key_of(one[\"term\"]) for one in [*items, *undated, *rest, *standing] if one.get(\"past\") or one.get(\"term\"))", "Counter(one[\"past\"] for one in [*items, *undated, *rest, *standing] if one.get(\"past\"))"),
    # put away
    (C + "__init__.py", "            if not one.get(\"past\") and any(ident in self._marks[\"ignored\"]", "            if any(ident in self._marks[\"ignored\"]"),
    (C + "__init__.py", "one[\"id\"] == ident and not one.get(\"past\") and one[\"sort\"] != sorts.EVENT)", "one[\"id\"] == ident and one[\"sort\"] != sorts.EVENT)"),
    (C + "__init__.py", "one[\"id\"] == ident and not one.get(\"past\") and one[\"sort\"] != sorts.EVENT)", "one[\"id\"] == ident and not one.get(\"past\"))"),
    (C + "__init__.py", "for one in [ident, *row.get(\"merged\", [])]:  # under every id the row stands for, as a tick is\n                self._marks[\"ignored\"]", "for one in [ident]:\n                self._marks[\"ignored\"]"),
    (C + "__init__.py", "            self._trim()\n            self._write_file()\n            return {\"ok\": True, \"listing\": self.listing()}\n\n    def sort_as", "            self._trim()\n            return {\"ok\": True, \"listing\": self.listing()}\n\n    def sort_as"),
    (C + "__init__.py", "            self._trim()\n            self._write_file()\n            return {\"ok\": True, \"listing\": self.listing()}\n\n    def sort_as", "            self._write_file()\n            return {\"ok\": True, \"listing\": self.listing()}\n\n    def sort_as"),
    (C + "__init__.py", "SAID = (\"done\", \"ignored\", \"sorts\", \"placed\")", "SAID = (\"done\", \"sorts\", \"placed\")"),
    (C + "__init__.py", "not in (\"ignored\", \"sorts\", \"whole\"", "not in (\"sorts\", \"whole\""),
    (C + "__init__.py", "{key: when for key, when in left.items() if isinstance(key, str) and isinstance(when, str)}", "dict(left)"),
    (C + "__init__.py", "            left = marks.get(\"ignored\") if isinstance(marks.get(\"ignored\"), dict) else {}\n", "            left = marks.get(\"ignored\") or {}\n"),
    (C + "__init__.py", "for marks in (self._marks[\"done\"], self._marks[\"ignored\"]) if len(ids) > 1 else ():", "for marks in (self._marks[\"done\"],) if len(ids) > 1 else ():"),
    (C + "__init__.py", "            for name in (\"done\", \"ignored\", \"sorts\"):\n", "            for name in (\"done\", \"sorts\"):\n"),
    (C + "__init__.py", "return ident in self._marks[\"done\"] or ident in self._marks[\"ignored\"]", "return ident in self._marks[\"done\"]"),
    (C + "__init__.py", "names=(\"done\", \"ignored\")) -> None:", "names=(\"done\",)) -> None:"),
    (C + "__init__.py", "                    self._marks[\"ignored\"].pop(ident, None)\n                continue\n", "                continue\n"),
    (C + "__init__.py", "\"site_dated\", \"ignored\")  # put on", "\"site_dated\")  # put on"),
    (C + "course_sites.py", "for name in (\"done\", \"ignored\", \"sorts\", \"placed\"):", "for name in (\"done\", \"sorts\", \"placed\"):"),
    ("concierge/ui/workspace/__init__.py", "self._places().ignore(ident, bool(on))", "self._places().ignore(ident, True)"),
    # what is told with nobody looking
    ("concierge/notices.py", " and not item.get(\"ignored\")", ""),
    ("concierge/notices.py", ", *ended]:", "]:"),
    ("concierge/notices.py", "one.get(\"past\") == just_over]", "one.get(\"past\")]"),
    ("concierge/notices.py", "isinstance(due.get(\"between\"), dict) else {}", "due.get(\"between\") else {}"),
    # the page
    (W + "due.js", "item && item.due && !item.ignored &&", "item && item.due &&"),
    (W + "due.js", "settled(item) || item.ignored || isEvent(item)) return false", "settled(item) || isEvent(item)) return false"),
    (W + "due.js", "begins > now ? ", "begins ? "),
    (W + "due.js", "text = !next ? ", "text = next === undefined ? "),
    (W + "due.js", "filter((item) => !isEvent(item) && !settled(item) && !passed(item, now)).length };\n  }\n\n  function tag", "filter(() => true).length };\n  }\n\n  function tag"),
    (W + "connections.js", "due.grades([...listing.due.items, ...justOver(listing)]", "due.grades([...listing.due.items]"),
    (W + "connections.js", "const forHome = () => (gap() ? [] : listedHere());", "const forHome = () => listedHere();"),
    (W + "connections.js", "!item.hidden && !item.ignored) : []);", "!item.hidden) : []);"),
    (W + "connections.js", "!item.past && !due.isEvent(item) && (Boolean(item.ignored)", "!due.isEvent(item) && (Boolean(item.ignored)"),
    (W + "connections.js", "!item.past && !due.isEvent(item) && (Boolean(item.ignored)", "!item.past && (Boolean(item.ignored)"),
    (W + "connections.js", "(!due.settled(item) && !item.graded));\n  async function ignore", "!due.settled(item));\n  async function ignore"),
    (W + "connections.js", "(!due.settled(item) && !item.graded));\n  async function ignore", "!item.graded);\n  async function ignore"),
    (W + "connections.js", "(Boolean(item.ignored) || (!due", "((!due"),
    (W + "connections.js", "return Boolean(thing && (thing.ignored || thing.past));", "return Boolean(thing && thing.past);"),
    (W + "connections.js", "return Boolean(thing && (thing.ignored || thing.past));", "return Boolean(thing && thing.ignored);"),
    (W + "connections.js", "if (await ignore(item, true)) toast(", "await ignore(item, true); toast("),
    (W + "connections.js", ".filter((rule) => rule.count)", ""),
    (W + "connections.js", "    if (gap()) return { ...due.lull(gap(), listedHere(), now), grades: null, late: 0 };\n", ""),
    (W + "connections.js", "const nothing = rest ? \"No assignments are listed between terms.\" : ", "const nothing = "),
    (W + "connections.js", "...(course || rest ? [] : offers()),", "...(course ? [] : offers()),"),
    (W + "connections.js", "...(course || rest ? [] : hiddenLines()),", "...(course ? [] : hiddenLines()),"),
    (W + "connections.js", "!item.hidden), ...justOver(told)], told.due.undated", "!item.hidden)], told.due.undated"),
    (W + "connections.js", "...(gap() ? [] : sites().news(now)), ", "...sites().news(now), "),
    (W + "connections.js", "const stand = rest ? el(", "const stand = null ? el("),
    (W + "connections.js", "(told.due.terms || []).some((term) => term.key === rest.over.key) ? button(", "true ? button("),
    (W + "coursework.js", ": !putAway(item) && (filter", ": (filter"),
    (W + "coursework.js", "Boolean(item.ignored) && !item.graded && !due.settled(item);", "Boolean(item.ignored);"),
    (W + "coursework.js", "    if (putAway(item)) return \"ignored\";\n", ""),
    (W + "coursework.js", "...(list ? [] : PLAIN), AWAY];", "...(list ? [] : PLAIN)];"),
    (W + "coursework.js", "return [...FIRST, ...PLAIN, AWAY];", "return [...FIRST, ...PLAIN];"),
    (W + "coursework.js", "(!item.past || item.past === ((places().gap() || { over: {} }).over.key))", "!item.past"),
    (W + "coursework.js", "(!item.past || item.past === ((places().gap() || { over: {} }).over.key))", "true"),
    (W + "coursework.js", "|| (places().gap() ? places().gap().next : null);", "|| null;"),
    (W + "coursework.js", "hint: !between ? \"now\" : current ? \"coming up\" : \"\"", "hint: \"now\""),
    (W + "coursework.js", "const here = between ? \"Between terms\" : \"This term\";", "const here = \"This term\";"),
    (W + "coursework.js", "[\"todo\", \"late\", \"unsaid\", \"loose\", \"ignored\"].includes(group) ? when", "[\"todo\", \"late\", \"unsaid\", \"loose\"].includes(group) ? when"),
    (W + "coursework.js", "between && !all.length ? `${between.over.name} is over.` : ", ""),
    (W + "coursework.js", "over || item.ignored || rules()", "over || rules()"),
    (W + "coursework.js", "    if (!between) return el(\"div\", \"cw-detail\", el(\"p\", \"part-quiet\", \"Nothing to show here.\"));\n", "    if (true) return el(\"div\", \"cw-detail\", el(\"p\", \"part-quiet\", \"Nothing to show here.\"));\n"),
    (W + "coursework.js", "const asked = sought ?", "sought = chosen; const asked = sought ?"),
    (W + "coursework.js", "    quarter = key;\n    chosen = \"\";\n", "    quarter = \"\";\n    chosen = \"\";\n"),
    (W + "pages.js", "item.kind === \"asking\" || !connections()", "!connections()"),
    (W + "pages.js", ".filter((item) => item.kind === \"asking\" || !connections().letGo((store.task(item.id) || {}).about));", ";"),
    (W + "handing.js", "item && !item.past && !item.ignored && !due()", "item && !item.past && !due()"),
    (W + "handing.js", "item && !item.past && !item.ignored && !due()", "item && !item.ignored && !due()"),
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
