"""What one real quarter showed, each line of its fixes broken on purpose, one at a time: a fault no test notices has no test.

    python evals/school/real-courses/planted_faults.py [log] [again=LOG]      # from the repository's top; prints what was caught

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
NEW = tests("real_courses")
faults.TESTS = {C + "alike.py": NEW, C + "__init__.py": NEW + tests("due_together", "taken", "schemes"), C + "sorts.py": NEW, C + "shape.py": NEW, C + "panopto.py": NEW, C + "canvas_whole.py": NEW, C + "websites.py": NEW + tests("websites"),
                "concierge/coverage.py": NEW, "concierge/execution.py": NEW + tests("execution"), "concierge/usage.py": tests("usage"), W + "due.js": NEW, W + "lectures.js": NEW, W + "coursework.js": NEW + tests("workspace_reader"), W + "reading.js": NEW + tests("workspace_review"),
                C + "dated.py": NEW + tests("websites"), C + "course_sites.py": NEW + tests("websites"), C + "grading.py": NEW, W + "sites.js": tests("workspace_sites"), W + "review.js": tests("workspace_found"), "concierge/hand_in.py": tests("hand_in")}

FAULTS = [
    # two names for one piece of work
    (C + "alike.py", "    if mine == theirs:\n        return True\n", ""),
    (C + "alike.py", "    if not mine or not theirs:\n        return False\n", ""),
    (C + "alike.py", "sorts.bare(one, course), sorts.bare(other, course)", "one, other"),
    (C + "alike.py", "if len(short) >= 2 and any(word[0].isdigit() for word in short):", "if len(short) >= 2:"),
    (C + "alike.py", "if len(short) >= 2 and any(word[0].isdigit() for word in short):", "if any(word[0].isdigit() for word in short):"),
    (C + "alike.py", "not any(_says_another(word) for word in [*before, *after]) and not any(word in dated.FAMILIES for word in after)", "not any(word in dated.FAMILIES for word in after)"),
    (C + "alike.py", " and not any(word in dated.FAMILIES for word in after):", ":"),
    (C + "alike.py", "known = len(short) >= 4 or not any(word[0].isdigit() for word in [*before, *after]) and", "known = len(short) >= 4 or"),
    (C + "alike.py", "known = len(short) >= 4 or not any(", "known = not any("),
    (C + "alike.py", " and (len(short) >= 3 or not any(word in dated.FAMILIES for word in before))", ""),
    (C + "alike.py", "    return (before, after) if at == len(short) else None\n", "    return (before, after)\n"),
    (C + "alike.py", "found.append(re.sub(r\"^0+(?=\\d)\", \"\", word))", "found.append(word)"),
    (C + "alike.py", "word[:-1] if len(word) > 3 and word.endswith(\"s\") and not word.endswith(\"ss\") else word", "word"),
    (C + "alike.py", "if head == same_head and any(word[0].isdigit() for word in head) and min(map(len, tails)) >= 2:", "if head == same_head and any(word[0].isdigit() for word in head):"),
    (C + "alike.py", "if head == same_head and any(word[0].isdigit() for word in head) and", "if any(word[0].isdigit() for word in head) and"),
    (C + "alike.py", "len(shared) * 5 >= max(map(len, tails)) * 4", "len(shared) >= 0"),
    (C + "alike.py", "{word[:5] for word in _tokens(parts[1]) if word not in SMALL}", "{word for word in _tokens(parts[1]) if word not in SMALL}"),
    (C + "__init__.py", "abs(_by(other) - _by(one)) < alike.WITHIN_HOURS * 3600", "abs(_by(other) - _by(one)) <= alike.WITHIN_HOURS * 3600"),
    (C + "__init__.py", "abs(_by(other) - _by(one)) < alike.WITHIN_HOURS * 3600", "_day(other) == _day(one)"),
    (C + "__init__.py", "        if other.get(\"kind\") != \"event\" and other.get(\"due\"):\n            by_course", "        if other.get(\"due\"):\n            by_course"),
    (C + "__init__.py", "        if one.get(\"due\") and one.get(\"kind\") != \"event\":\n            fits", "        if one.get(\"due\"):\n            fits"),
    (C + "__init__.py", "if (not one.get(\"of\") or other[\"source\"] == one[\"of\"]) and names.get(one[\"source\"], \"\") not in other.get(\"also\", []) and abs(", "if names.get(one[\"source\"], \"\") not in other.get(\"also\", []) and abs("),
    (C + "__init__.py", "and names.get(one[\"source\"], \"\") not in other.get(\"also\", []) and abs(", "and abs("),
    (C + "__init__.py", "and _same_term(one, other, placed) and alike.alike(", "and alike.alike("),
    (C + "__init__.py", "alike.alike(one[\"title\"], other[\"title\"], one.get(\"course\", \"\"))", "_same_name(one[\"title\"]) == _same_name(other[\"title\"])"),
    (C + "__init__.py", "        if len(found) != 1 or wanted[(one[\"source\"], id(found[0]))] != 1:", "        if not found or wanted[(one[\"source\"], id(found[0]))] != 1:"),
    (C + "__init__.py", "        if len(found) != 1 or wanted[(one[\"source\"], id(found[0]))] != 1:", "        if len(found) != 1:"),
    (C + "__init__.py", "        if apart:\n            match[\"twin\"] = apart\n", ""),
    (C + "__init__.py", "if _day(one) != _day(match) else None\n        _join", "\n        _join"),
    (C + "__init__.py", "        lists[\"items\" if on(match) else \"older\"].append(match)\n    for name", "        lists[\"older\"].append(match)\n    for name"),
    (C + "__init__.py", "            pairs, alone = pairs + near, [one for one in alone if not any(one is each for each, _ in near)]\n", ""),
    # what is owed, and what may be drafted
    (C + "__init__.py", " or self._quizzes(one, one.get(\"group\", \"\"))", ""),
    (C + "__init__.py", "                if one[\"sort\"] == sorts.TO_HAND_IN and not one.get(\"sorted\") and self._quizzes(one, found[\"label\"]):\n                    one[\"no_draft\"] = True\n", ""),
    (C + "__init__.py", "one[\"sort\"] == sorts.TO_HAND_IN and not one.get(\"sorted\") and self._quizzes(one, found[\"label\"])", "one[\"sort\"] == sorts.TO_HAND_IN and self._quizzes(one, found[\"label\"])"),
    (C + "__init__.py", " and not taken.WORK.search(one[\"title\"]) and not sorts.NOT_AN_EXAM.search(one[\"title\"])", " and not sorts.NOT_AN_EXAM.search(one[\"title\"])"),
    (C + "__init__.py", " and not taken.WORK.search(one[\"title\"]) and not sorts.NOT_AN_EXAM.search(one[\"title\"])", " and not taken.WORK.search(one[\"title\"])"),
    (C + "__init__.py", "(sorts.OPTIONAL.search(one[\"title\"]) or sorts.OPTIONAL.search(one.get(\"group\", \"\")))", "sorts.OPTIONAL.search(one[\"title\"])"),
    (C + "__init__.py", "(sorts.OPTIONAL.search(one[\"title\"]) or sorts.OPTIONAL.search(one.get(\"group\", \"\")))", "sorts.OPTIONAL.search(one.get(\"group\", \"\"))"),
    (C + "__init__.py", "            if not mine and one[\"sort\"] != sorts.EVENT and (sorts.OPTIONAL", "            if one[\"sort\"] != sorts.EVENT and (sorts.OPTIONAL"),
    (C + "__init__.py", "one[\"sort\"] == sorts.OTHER and not one.get(\"sorted\") and not one.get(\"nothing\")", "one[\"sort\"] == sorts.OTHER and not one.get(\"nothing\")"),
    (C + "__init__.py", "not one.get(\"nothing\") and one.get(\"kind\") != \"event\" and found[\"weight\"] and", "one.get(\"kind\") != \"event\" and found[\"weight\"] and"),
    (C + "__init__.py", "and found[\"weight\"] and sorts.CHECK_IN.search(one[\"title\"]):", "and sorts.CHECK_IN.search(one[\"title\"]):"),
    (C + "__init__.py", "and found[\"weight\"] and sorts.CHECK_IN.search(one[\"title\"]):", "and found[\"weight\"]:"),
    (C + "canvas_whole.py", "    if one.get(\"rubric\"):\n        return False\n", ""),
    (C + "canvas_whole.py", "0 <= score <= MOST_PERCENT", "0 <= score < 1000"),
    # a lecture's day, and its place
    (C + "panopto.py", "own_day(str(row.get(\"Name\") or \"\"), _when(row.get(\"StartTime\") or row.get(\"CreatedDate\")))", "_when(row.get(\"StartTime\") or row.get(\"CreatedDate\"))"),
    (C + "__init__.py", "\"at\": own_day(line[\"name\"], line[\"at\"]),", "\"at\": line[\"at\"],"),
    (C + "shape.py", "if abs((date.fromisoformat(at) - said).days) <= 3 else at", ""),
    (C + "shape.py", "if then.date() == said or abs((then.date() - said).days) > 3:", "if then.date() == said:"),
    (C + "shape.py", "r\"(?<!\\d)(20\\d{2})", "r\"(20\\d{2})"),
    (C + "__init__.py", " + len(kept.get(\"rows\") or kept.get(\"got\") or {})}", "}"),
    # a course's own website
    (C + "websites.py", "pages = [link for link in mine if link[\"code\"] and _is_home(link[\"url\"])]", "pages = []"),
    (C + "websites.py", "pages = [link for link in mine if link[\"code\"] and _is_home(link[\"url\"])]", "pages = [link for link in mine if _is_home(link[\"url\"])]"),
    (C + "websites.py", "pages = [link for link in mine if link[\"code\"] and _is_home(link[\"url\"])]", "pages = [link for link in mine if link[\"code\"]]"),
    (C + "websites.py", "start = min(pages, key=lambda link: len(link[\"url\"])) if pages else None", "start = max(pages, key=lambda link: len(link[\"url\"])) if pages else None"),
    (C + "websites.py", " or next((what for what, names in SHUT_HOSTS.items() if names.search(host)), \"\")", ""),
    # a page's rows and names
    (C + "dated.py", "(?(before),?)", ",?"),
    (C + "dated.py", "(?(before),?)", ""),
    (C + "dated.py", "(?:homework|hwk?|lab|ps|pset|proj|project)\\d{1,2}(?!\\d)|", ""),
    (C + "dated.py", "            if any(SAT.match(text) and not ONLY_SORT.match(text) and not NOT_SAT.search(text) for text, _ in row):\n                handled |= {nth for nth, (text, _) in enumerate(row) if ONLY_SORT.match(text)}\n", ""),
    (C + "dated.py", "and not ONLY_SORT.match(text) and not NOT_SAT.search(text) for text", "and not ONLY_SORT.match(text) for text"),
    (C + "dated.py", "if CELL_DUE.match(text) and _hits(text) and not _named(text)] if head is None and len(row) > 1 else []", "if _hits(text) and not _named(text)] if head is None and len(row) > 1 else []"),
    (C + "dated.py", "if CELL_DUE.match(text) and _hits(text) and not _named(text)] if head is None and len(row) > 1 else []", "if False]"),
    (C + "dated.py", "        whole = [one for one in named if not ONLY_SORT.match(one[0]) and not ONLY_WORK.match(one[0])]\n", "        whole = named\n"),
    (C + "dated.py", "        if piece and sort and whole in ([], [piece]):\n            return f\"{sort[0].strip()} {piece[0]}\", piece[1]\n", ""),
    (C + "dated.py", "    if same_day:\n        this, that", "    if True:\n        this, that"),
    (C + "dated.py", "return this <= that or that <= this", "return this == that"),
    (C + "dated.py", "return this <= that or that <= this", "return True"),
    (C + "dated.py", "if words and words <= WHICH_EXAM else None", "if words else None"),
    (C + "course_sites.py", "if row.get(\"due\") and self._own_day(row) == self._own_day(one) and alike.alike(", "if alike.alike("),
    (C + "course_sites.py", "fits = [row for row in theirs if row.get(\"due\") and self._own_day(row) == self._own_day(one) and alike.alike(one[\"title\"], row[\"title\"], one[\"course\"])]", "fits = []"),
    (C + "grading.py", "\"ps\": \"problem set\", ", ""),
    (W + "sites.js", "    if (!site.state) return \"waiting its turn to be read\";\n", ""),
    # slanted words
    (W + "reading.js", "...(at % 2 ? { slanted: true } : {})", ""),
    (W + "reading.js", "/(?<![\\w*^$\\\\])\\*(?=[^\\s*$])", "/\\*(?=[^\\s*$])"),
    (W + "review.js", "piece.slanted ? [el(\"i\", \"\", ...drawn(piece.text))] : ", ""),
    ("concierge/hand_in.py", "SLANTED.sub(r\"<em>\\1</em>\", BOLD.sub(r\"<strong>\\1</strong>\", THREE_STARS.sub(r\"**\\1**\", said)))", "BOLD.sub(r\"<strong>\\1</strong>\", THREE_STARS.sub(r\"**\\1**\", said))"),
    ("concierge/hand_in.py", "SLANTED.sub(r\"\\1\", BOLD.sub(r\"\\1\", THREE_STARS.sub(r\"**\\1**\", said)))", "BOLD.sub(r\"\\1\", THREE_STARS.sub(r\"**\\1**\", said))"),
    ("concierge/hand_in.py", "(?<![\\w*^$\\\\])\\*(?=[^\\s*$])", "\\*(?=[^\\s*$])"),
    # what is said
    ("concierge/coverage.py", " and not self.question:", ":"),
    ("concierge/execution.py", "        self.ledger.question = bool(brief.get(\"question\"))", "        self.ledger.question = False"),
    ("concierge/usage.py", "                continue  # started again since", "                pass  # started again since"),
    (W + "due.js", "OWED.includes(item.state) && !item.ticked && !item.optional;", "OWED.includes(item.state) && !item.ticked;"),
    (W + "due.js", "&& !isOther(item) && !item.optional && !settled(item)).length;", "&& !isOther(item) && !settled(item)).length;"),
    (W + "due.js", "    if (item.optional && !settled(item)) return", "    if (item.optional) return"),
    (W + "due.js", "    if (item.optional && !settled(item)) return { words: \"Optional\", key: \"\" };\n", ""),
    (W + "lectures.js", ": space || past ? \"\" :", ": space ? \"\" :"),
    (W + "coursework.js", "&& item.ref && !item.bare) || item.paper", "&& item.ref) || item.paper"),
    (W + "coursework.js", "read.points === \"1\" ? \"point\" : \"points\"", "\"points\""),
    (W + "coursework.js", "read.how.filter((one) => /^(?:at|on) /.test(one))", "[]"),
    (W + "coursework.js", "&& (!item.part || Boolean(one.part && one.part.name === item.part.name));", ";"),
    (W + "coursework.js", "(!every.length || Boolean(body(read).length || papersOf(read).length));", "true;"),
    (W + "coursework.js", "const theirs = every.some((one) => one.from === \"added\" && (one.material || []).some((each) => !each.from));", "const theirs = false;"),
    (W + "coursework.js", "(ways.includes(wayOf[item.id]) ? wayOf[item.id] : theirs", "(theirs"),
    (W + "coursework.js", "reading.ofTheWork(words) ? \"added\" : \"folders\"", "\"added\""),
    (W + "coursework.js", "typed[item.id] = box.value; if (!off) says(wayFor(box.value));", "typed[item.id] = box.value;"),
    (W + "coursework.js", "const by = wayFor(words);", "const by = way;"),
    (W + "coursework.js", "const trouble = fetchesFor(by) ? await bring(item, space, place, read) : \"\";\n        const done = trouble ? { ok: false, why: trouble } : await store.ask(space.id, words, \"\", item, by);", "const trouble = \"\";\n        const done = await store.ask(space.id, words, \"\", item, by);"),
    (W + "reading.js", "due(?! to\\b)", "due"),
    (W + "reading.js", "|\\bpart \\([a-z]\\)", ""),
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
