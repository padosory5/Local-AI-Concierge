"""Faults planted one at a time in "AI in your courses" (built 25 December 2026): the lines code finds, what the model may make of them,
what is kept, what is held back, and the pages. A fault no test catches is a gap in the tests. The harness is the lectures build's: the
repository itself is never changed.

    python evals/school/ai-rules/planted_faults.py [log]     # from the repository's top"""
import importlib.util
import shutil
import types
from pathlib import Path

spec = importlib.util.spec_from_file_location("harness", Path(__file__).parents[1] / "lectures" / "planted_faults.py")
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


def copytree(name, to, **more):
    """The harness's copy, and with it what the tests read of evals/: the kept syllabuses, and the made-up homework of tests/test_drafting.py."""
    if str(name) == "tests":
        for folder, kind in (("papers", "*.pdf"), ("ai-rules", "*.json")):
            (Path(to).parent / "evals/school" / folder).mkdir(parents=True)
            for one in Path("evals/school", folder).glob(kind):
                shutil.copy(one, Path(to).parent / "evals/school" / folder / one.name)
    return shutil.copytree(name, to, **more)


harness.shutil = types.SimpleNamespace(copytree=copytree, ignore_patterns=shutil.ignore_patterns, rmtree=shutil.rmtree)

WEB = "concierge/ui/workspace/web/"
L, R, W, C = "concierge/connections/ai_lines.py", "concierge/ai_rules.py", "concierge/ui/workspace/__init__.py", "concierge/connections/__init__.py"
WHOLE, CANVAS = "concierge/connections/canvas_whole.py", "concierge/connections/canvas.py"
PAGE, STORE, COURSE, CARDS, HOME, LECT, ASK = WEB + "rules.js", WEB + "store.js", WEB + "coursework.js", WEB + "connections.js", WEB + "pages.js", WEB + "lectures.js", WEB + "asking.js"
ENGINE, DRAWN = "tests/test_ai_rules.py", "tests/test_workspace_rules.py"
harness.TESTS = {L: [ENGINE], R: [ENGINE], W: [ENGINE], C: [ENGINE], WHOLE: [ENGINE], CANVAS: [ENGINE], PAGE: [DRAWN], STORE: [DRAWN], COURSE: [DRAWN], CARDS: [DRAWN], HOME: [DRAWN], LECT: [DRAWN, "tests/test_workspace_lectures.py"], ASK: [DRAWN]}
harness.FAULTS = [
    # ---- the lines
    ("a surname's full stop ends the sentence", L, "held = INITIALS.sub(lambda name: name.group().replace(\" \", \"\\u00a0\"), str(text or \"\"))", "held = str(text or \"\")"),
    ("a person's initials are AI", L, " or (letters and not INITIALS.match(line, hit.start())):", " or letters:"),
    ("the letters mean AI whatever the syllabus says they mean", L, "letters = not any(ANOTHER_AI.search(text) for _, text in told)\n    under", "letters = True\n    under"),
    ("lower-case ai inside a word counts", L, "(?<![A-Za-z0-9.])(?-i:A\\.?\\s?I\\.?)(?![A-Za-z0-9])", "AI"),
    ("a painter called Claude is AI", L, "(?!\\s+(?-i:[A-Z])[a-z])|gemini", "|gemini"),
    ("a list isn't the line's above it", L, "and out and not out[-1][0] and (", "and False and ("),
    ("a list under such a line is cut", L, "took = lines[first:] if \":\\n\" in text else lines[first:named[-1] + 1 + AFTER]", "took = lines[first:named[-1] + 1]"),
    ("what stands under a heading is missed", L, "        elif under and (under == UNDER or rule.search(text)):", "        elif False:"),
    ("everything after a heading is under it", L, "            under = UNDER if (at or not course) and names_it(text, letters) else 0", "            under = UNDER if names_it(text, letters) else under"),
    ("the course's own name is a heading of a rule", L, "(at or not course) and names_it", "names_it"),
    ("a page called its AI policy isn't", L, "(at or not course) and names_it", "at and names_it"),
    ("any paragraph that names AI is a rule", L, "if named and any(rule.search(line) for line in lines[named[0]:named[-1] + 1 + NEAR]):", "if named:"),
    ("a later paragraph on those tools is missed", L, " or (out and THOSE.search(line))]", "]"),
    ("those tools count before any was named", L, "(out and THOSE.search(line))", "THOSE.search(line)"),
    ("the sentence that says whose the work is is missed", L, "first = named[0] - 1 if named[0] and WHOSE.search(lines[named[0] - 1]) else named[0]", "first = named[0]"),
    ("the sentences after it are missed", L, "AFTER = 4 ", "AFTER = 0 "),
    ("the same line is kept twice", L, " for line in took if line[:MAX_LINE] not in out]", " for line in took]"),
    ("a rule has no end", L, "    return out[:MAX_LINES]", "    return out"),
    ("a bare No AI is no rule", L, "|no (?:use of )?(?:generative )?(?:ai|chatbots?|chatgpt))\\b|금지|허용|사용", ")\\b|금지|허용|사용"),
    ("spaces change the words", L, "\" \".join(one.split()) for one in lines", "one for one in lines"),
    # ---- from what was read
    ("hidden words are read", WHOLE, "    told, base = [], site_of(handed)\n    for course in _courses(handed):\n        if course.get(\"skipped\") == PAST or course.get(\"over\") is True", "    told, base = [], site_of(handed)\n    for course in _courses(handed):\n        if course.get(\"skipped\") == PAST"),
    ("a file it links to isn't read", WHOLE, "    parts += [(line[\"name\"], ai_lines.found(", "    parts += [] and [(line[\"name\"], ai_lines.found("),
    ("the course's pages aren't read", WHOLE, "            parts.append((f\"the page “{page['title']}”\", lines))\n", ""),
    ("any page's use of AI is a rule", WHOLE, "ai_lines.RULE if page[\"front\"] or ON_AI.search(page[\"title\"]) else ai_lines.TOLD", "ai_lines.RULE"),
    ("a line said twice is shown twice", WHOLE, "new = [line for line in lines if line not in had]", "new = list(lines)"),
    ("a syllabus not read says nothing about AI", WHOLE, "\"seen\": not unread and (", "\"seen\": ("),
    ("a scrap of a page is a syllabus read", WHOLE, "len(markup.text_of(read).split()) >= 40 or any(", "True or any("),
    ("every file it links to is the syllabus", WHOLE, "if A_SYLLABUS.search(line[\"name\"]) or len(markup.text_of(read).split()) < 40]", "]"),
    ("a syllabus that names AI says nothing about it", WHOLE, "found = [{\"from\": where, \"lines\": lines} for where, lines in named if lines][:1]", "found = []"),
    ("what only names AI is told as a rule", WHOLE, "\"found\": found, \"sure\": sure,", "\"found\": found, \"sure\": True,"),
    ("a term that is over is told of", C, "for one in self._ai[key][1] if terms.key_of(one[\"term\"]) not in gone]", "for one in self._ai[key][1]]"),
    ("a syllabus is read through at every look", C, "if self._ai.get(key, (\"\", []))[0] != mark or self.practice:", "if True:"),
    ("a new reading changes nothing", C, "if self._ai.get(key, (\"\", []))[0] != mark or self.practice:", "if key not in self._ai:"),
    ("an assignment's own words are found nowhere", C, "ai_lines.found(ai_lines.pieces(asked.body(told)), ai_lines.TOLD, course=False)", "[]"),
    ("an essay on AI has a rule on it", C, "asked.body(told)), ai_lines.TOLD, course=False)", "asked.body(told)), ai_lines.RULE, course=False)"),
    # ---- what they mean
    ("ask first may always be said", R, "((\"ask\", ASKS.search(text)),", "((\"ask\", True),"),
    ("it varies may always be said", R, "(\"varies\", VARIES.search(text))):", "(\"varies\", True)):"),
    ("the form is changed for good", R, "copy.deepcopy(FORM)", "FORM"),
    ("a bare ban is only on what is handed in", R, "STUDY if study == \"yes\" or HANDED.search(\"\\n\".join(lines)) else \"\"", "STUDY"),
    ("a total ban is read as less", R, "{\"no\": NONE if study == \"no\" else", "{\"no\": STUDY if study == \"no\" else"),
    ("fine is taken where the words ask to be told", R, "SAY if say else \"\" if TELLS.search(\"\\n\".join(lines)) else FINE", "SAY if say else FINE"),
    ("having to say so is lost", R, "answer = SAY if say else", "answer = FINE if say else"),
    ("a yes that forbids studying is fine", R, "if draft == \"yes\" and study in (\"yes\", \"unsaid\"):", "if draft == \"yes\":"),
    # ---- what is kept
    ("the listing waits for the model", R, "            self._going = threading.Thread(target=self._go_through, args=(wordings,), daemon=True)\n            self._going.start()", "            self._go_through(wordings)"),
    ("a wording is read again at every look", R, "\"reading\": bool(sure and not read and self._reader", "\"reading\": bool(sure and self._reader"),
    ("a model that isn't there is asked at every look", R, " and mark not in self._failed),", "),"),
    ("it is never asked again", R, "            self._failed.clear()", "            pass"),
    ("the page isn't told when it was read", R, "            self._tell()\n", "            pass\n"),
    ("the model is asked what no rule means", R, "sure = bool(mark) and one.get(\"sure\") is not False", "sure = bool(mark)"),
    ("their word stands for other words too", R, "changed = bool(said and mark and said[\"mark\"] != mark)", "changed = False"),
    ("their word is lost when the words are gone", R, "changed = bool(said and mark and said[\"mark\"] != mark)", "changed = bool(said and said[\"mark\"] != mark)"),
    ("last term's word stands this term", R, "if said and said[\"term\"] and one.get(\"term\") and said[\"term\"] != one[\"term\"]:", "if False:"),
    ("what they said before isn't told", R, "\"was\": said[\"answer\"] if changed else \"\",", "\"was\": \"\","),
    ("a course answered by hand is forgotten", R, "            rows.setdefault(key, {\"course\": said[\"course\"], \"term\": said[\"term\"], \"lines\": [], \"unknown\": True})", "            pass"),
    ("one assignment can differ by assignment", R, "(ANSWERS if not thing else THING_ANSWERS)", "ANSWERS"),
    ("any answer is taken", R, "        if answer not in (ANSWERS if not thing else THING_ANSWERS) or not course_key(name):", "        if not course_key(name):"),
    ("Home tells of it again and again", R, " and self._told_as(key, mark, state) not in self._kept[\"told\"]}", "}"),
    ("new words aren't told of", R, "        return f\"{key}@{mark or state}\"", "        return key"),
    ("a file changed by hand is taken as it is", R, " if one.get(\"answer\") in ANSWERS}", "}"),
    ("nothing is written down", R, "        if self._path:\n            write_whole(", "        if False:\n            write_whole("),
    ("saying it again keeps the instructor's yes", R, "\"when\": self._now().astimezone(timezone.utc).strftime(\"%Y-%m-%dT%H:%M:%SZ\"), \"agreed\": False}", "\"when\": self._now().astimezone(timezone.utc).strftime(\"%Y-%m-%dT%H:%M:%SZ\"), \"agreed\": True}"),
    ("the instructor agrees to anything", R, "            if said and said[\"answer\"] == ASK:", "            if said:"),
    # ---- what it holds back
    ("drafts start where none is allowed", R, "why = (NOT_ALLOWED if said[\"answer\"] in NO_DRAFTS else", "why = (\"\" if said[\"answer\"] in NO_DRAFTS else"),
    ("drafts start before the instructor agreed", R, "ASK_FIRST if said[\"answer\"] == ASK and not said[\"agreed\"] else", "ASK_FIRST if False else"),
    ("drafts start where it differs and nothing was said", R, "EACH_DIFFERS if said[\"answer\"] == DIFFERS", "\"\" if said[\"answer\"] == DIFFERS"),
    ("drafts start before the rule was answered", R, "else NOT_SAID if row[\"state\"] == \"found\" and not said[\"answer\"] else \"\")", "else \"\")"),
    ("one assignment's own answer counts for nothing", R, "        said = own or row\n", "        said = row\n"),
    ("a question starts with no AI at all", R, "        if row[\"answer\"] == NONE and not own:", "        if row[\"answer\"] == NONE and not own and brief.get(\"draft\") is not None:"),
    ("write it for me is asked", R, "            if FOR_ME.search(str(asked or \"\")):", "            if False:"),
    ("the agent isn't told to explain", R, "(str(agent.get(\"instructions\") or \"\").strip(), EXPLAIN_ONLY)", "(str(agent.get(\"instructions\") or \"\").strip(), \"\")"),
    ("its own instructions are lost", R, "(str(agent.get(\"instructions\") or \"\").strip(), EXPLAIN_ONLY)", "(EXPLAIN_ONLY,)"),
    ("every task there is told to explain", R, "if said[\"answer\"] == STUDY and brief.get(\"question\"):", "if said[\"answer\"] == STUDY:"),
    # ---- the window's side
    ("the app's side holds nothing", W, "return {\"ok\": False, \"why\": why} if why else self._runtime.start(self._voiced(brief))", "return self._runtime.start(self._voiced(brief))"),
    ("the page isn't told a rule was read", W, "self._window.evaluate_js(\"window.noir.rules.heard()\")", "pass"),
    ("a reading that failed isn't tried after the places were read", W, "            self._ai().look_again()\n", ""),
    ("one assignment's answer is its course's", W, "told.get(\"answer\"), told.get(\"thing\"), told.get(\"mark\"))", "told.get(\"answer\"))"),
    ("Got it does nothing", W, "return rules.seen() if what == \"seen\" else rules.listing()", "return rules.listing()"),
    # ---- the pages
    ("something is picked for them", PAGE, "        one.setAttribute(\"aria-pressed\", \"false\");\n", "        one.setAttribute(\"aria-pressed\", String(kind === \"study\"));\n"),
    ("Save can be pressed with nothing picked", PAGE, "      keep.disabled = true;\n      const shown", "      const shown"),
    ("two answers look picked", PAGE, "String(kinds[at] === kind)", "String(kinds[at] === kind || each.attrs[\"aria-pressed\"] === \"true\")"),
    ("a refused answer closes the question", PAGE, "if (kept) shown.close(); else keep.disabled = false;", "shown.close();"),
    ("a draft goes on without an answer", PAGE, "      if (now.state === \"unsaid\" ? !(await askCourse(now.row)) :", "      if (now.state === \"unsaid\" ? (await askCourse(now.row), false) :"),
    ("a draft goes on whatever was answered", PAGE, "    for (let turn = 0; turn < 3; turn += 1) {\n      const now = verdict(item, read);\n      if (now.ok) return true;", "    for (let turn = 0; turn < 3; turn += 1) {\n      const now = verdict(item, read);\n      if (now.ok || turn) return true;"),
    ("an assignment's own words come after its course's", PAGE, "    if (!said && lines.length) return as(\"own\");\n", ""),
    ("what was said of other words still stands", PAGE, "one && (!own || one.mark === own.mark)", "one"),
    ("Draft it is offered where none is allowed", PAGE, "const offers = (item) => ![\"no\", \"none\", \"ask\"].includes(verdict(item).state);", "const offers = () => true;"),
    ("a rule still being read needs them", PAGE, "!row.answer && !row.reading && (row.was || !row.means))", "!row.answer && (row.was || !row.means))"),
    ("a reading Noir is sure of needs them", PAGE, "!row.reading && (row.was || !row.means))", "!row.reading)"),
    ("changed words need nobody", PAGE, "(row.was || !row.means)", "!row.means"),
    ("Home tells all of it always", PAGE, "told.courses.filter((one) => one.fresh)", "told.courses"),
    ("a course Noir can't tell isn't told apart", PAGE, "row.state === \"found\" && !row.answer && !row.means && !row.reading ? \"need\" : \"\"", "\"\""),
    ("That's right says something else", PAGE, "act(\"say\", { course: row.course, answer: row.means })", "act(\"say\", { course: row.course, answer: \"fine\" })"),
    ("a long rule is never whole", PAGE, "const open = whole[key] || lines.length <= SHOWN + 1;", "const open = false;"),
    ("a file not read isn't said", PAGE, "row.unread.length ? `Its syllabus links to", "false ? `Its syllabus links to"),
    ("the draft made before is said not to be written", PAGE, "if (!help && [\"no\", \"none\"].includes(now.state))", "if (false)"),
    ("there is nothing Noir can do instead", PAGE, "chips = help ? chipsFor(item, help) : [];", "chips = [];"),
    ("a chip asks for the answer", PAGE, "asks for, in plain words. Don't answer it.`", "asks for, and answer it.`"),
    ("the course's page has no way to say the instructor agreed", PAGE, "row.answer === \"ask\" && !row.agreed ? [button(", "false ? [button("),
    ("the agreement is said of the course for one assignment", PAGE, "...(now.said ? { thing: ", "...(false ? { thing: "),
    ("an assignment's answer is kept with no words", PAGE, "thing: item.id, mark: now.mark })", "thing: item.id, mark: \"\" })"),
    ("a kept part is said to be edited", PAGE, "kinds[part.by === \"noir\" ? \"kept\" :", "kinds[part.by === \"noir\" ? \"edited\" :"),
    ("a light change is said to be written anew", PAGE, "stands(was.answer, part.answer) < STANDS", "true"),
    ("a part written anew is said to be edited", PAGE, "stands(was.answer, part.answer) < STANDS", "false"),
    ("the line counts itself", PAGE, "      if (isCredit(part)) continue;\n", ""),
    ("a second call isn't said", PAGE, "runs.length > 1 ? \" and to write it again with changes I asked for\" : \"\"", "\"\""),
    ("questions asked aren't said", PAGE, "${questions ? \" I also asked Noir questions about it.\" : \"\"}", ""),
    ("the line is offered while it stands", PAGE, "    if (there && (there.wrote ? there.wrote === line : there.answer === line)) return null;", "    if (false) return null;"),
    ("the line is never offered again", PAGE, "    if (there && (there.wrote ? there.wrote === line : there.answer === line)) return null;", "    if (there) return null;"),
    ("what they typed is lost at a redraw", PAGE, "typed[version.id].of === line ? typed[version.id] :", "false ? typed[version.id] :"),
    ("the line is asked for everywhere", PAGE, "if (now.answer !== \"say\" ||", "if ("),
    ("the ask box is on with no AI at all", PAGE, "return Boolean(row && row.answer === \"none\");", "return false;"),
    ("a silent syllabus isn't said before a draft", PAGE, "    return row && row.state === \"silent\" ? `Noir found nothing about AI in ${row.course}'s syllabus.` :", "    return row && row.state === \"silent\" ? \"\" :"),
    ("the app's side isn't told which course", STORE, "return course ? { course, ...(what.about ? { thing: what.about.id } : {}) } : {};", "return {};"),
    ("the app's side isn't told it is a question", STORE, "...aboutOf(what), ...(what.question ? { question: true } : {}),", "...aboutOf(what),"),
    ("the line is added beside the one there", STORE, "    if (at < 0) mine.draft.parts.push(part); else mine.draft.parts[at] = part;", "    mine.draft.parts.push(part);"),
    ("Noir's version is changed by the line", STORE, "    const mine = ownVersion(one);\n    const part = { part: name,", "    const mine = one;\n    const part = { part: name,"),
    ("a checked draft waits again", STORE, "      state: one.state, material: one.material || [],", "      state: \"review\", material: one.material || [],"),
    ("the text of the draft hasn't the line", STORE, "    if (at < 0) mine.draft.parts.push(part); else mine.draft.parts[at] = part;\n    rewritten(mine);", "    if (at < 0) mine.draft.parts.push(part); else mine.draft.parts[at] = part;"),
    ("Draft it stands on Home where none may be", COURSE, " || due.settled(item) || !rules().offers(item)) return false;", " || due.settled(item)) return false;"),
    ("the question comes after the Space", COURSE, "      if (!(await rules().pass(item))) return undefined;  //", "      //"),
    ("a draft from its own page asks nothing", COURSE, "    if (!(await rules().pass(item, read))) { app().render(); return false; }  //", "    //"),
    ("the tab is the draft's where there will be none", COURSE, "[\"no\", \"none\"].includes(rules().verdict(item, read || undefined).state) ? \"Your answer\"", "false ? \"Your answer\""),
    ("questions wait for an answer that won't come", COURSE, "questionRow(one)))) : null];\n    // No draft yet", "questionRow(one), noAnswer(\"Noir hasn't answered this yet.\")))) : null];\n    // No draft yet"),
    ("an answer for this one can't be changed", COURSE, "      rules().own(item, read),\n", ""),
    ("a course's page doesn't lead with it", COURSE, "el(\"div\", \"cw-main\", ...ruled(read),", "el(\"div\", \"cw-main\","),
    ("Start on it stands with no AI at all", COURSE, "over || rules().off(item.course) ? null :", "over ? null :"),
    ("Start on it stands on Home with no AI at all", CARDS, "window.noir.rules.off(item.course) ? null :", ""),
    ("a syllabus read again isn't looked at", CARDS, "    if (window.noir.rules) window.noir.rules.heard();", "    //"),
    ("Home's count leaves it out", HOME, "const needs = waiting.length + rules.length +", "const needs = waiting.length +"),
    ("notes are offered with no AI at all", LECT, "if (past || window.noir.rules.off(course.name)) return null;", "if (past) return null;"),
    ("a Space's box is on with no AI at all", ASK, "    box.disabled = off || !who.length;", "    box.disabled = !who.length;"),
]

if __name__ == "__main__":
    harness.main()
