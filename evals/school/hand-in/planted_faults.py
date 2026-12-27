"""Faults planted one at a time in "Hand it in" (built 25 December 2026): what goes, how it stands, the page that is opened, what came of it, the
helper that fills a box, and the pages. A fault no test catches is a gap in the tests. The harness is the lectures build's: the repository
itself is never changed.

    python evals/school/hand-in/planted_faults.py [log]     # from the repository's top"""
import importlib.util
import shutil
import types
from pathlib import Path

spec = importlib.util.spec_from_file_location("harness", Path(__file__).parents[1] / "lectures" / "planted_faults.py")
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


def copytree(name, to, **more):
    """The harness's copy, and with it the made-up homework tests/test_drafting.py reads."""
    if str(name) == "tests":
        (Path(to).parent / "evals/school/papers").mkdir(parents=True)
        for one in Path("evals/school/papers").glob("*.pdf"):
            shutil.copy(one, Path(to).parent / "evals/school/papers" / one.name)
    return shutil.copytree(name, to, **more)


harness.shutil = types.SimpleNamespace(copytree=copytree, ignore_patterns=shutil.ignore_patterns, rmtree=shutil.rmtree)

WEB = "concierge/ui/workspace/web/"
H, C, WHOLE, W = "concierge/hand_in.py", "concierge/connections/__init__.py", "concierge/connections/canvas_whole.py", "concierge/ui/workspace/__init__.py"
HOST, SIDE, OWN, HELP = "concierge/browser/host.py", "concierge/browser/__init__.py", "concierge/browser/own.py", "concierge/browser/extension/background.js"
PAGE, STORE, COURSE, CARDS, HOME, RULES, REVIEW, READING = WEB + "handing.js", WEB + "store.js", WEB + "coursework.js", WEB + "connections.js", WEB + "pages.js", WEB + "rules.js", WEB + "review.js", WEB + "reading.js"
ENGINE, DRAWN, PLAYED, READER = "tests/test_hand_in.py", "tests/test_workspace_handing.py", "tests/test_browser_helper.py", "tests/test_own_browser.py"
harness.TESTS = {H: [ENGINE], C: [ENGINE], WHOLE: [ENGINE], W: [ENGINE], HOST: [ENGINE, PLAYED], SIDE: [ENGINE, PLAYED], OWN: [READER], HELP: [PLAYED], PAGE: [DRAWN], STORE: [DRAWN], COURSE: [DRAWN], CARDS: [DRAWN], HOME: [DRAWN], RULES: [DRAWN], REVIEW: [DRAWN], READING: [DRAWN]}
harness.FAULTS = [
    # ---- what goes
    ("a model's markup goes in as markup", H, "said = CODE.sub(r\"<code>\\1</code>\", BOLD.sub(r\"<strong>\\1</strong>\", html.escape(text, quote=False)))", "said = CODE.sub(r\"<code>\\1</code>\", BOLD.sub(r\"<strong>\\1</strong>\", text))"),
    ("a head goes in as markup", H, "<p><strong>{html.escape(one['head'], quote=False)}</strong></p>", "<p>{one['head']}</p>"),
    ("money is a formula", H, "if hit.group(\"line\") and not LOOKS_MATHS.search(body):", "if False:"),
    ("a dollar in code is a formula", H, "        if hit.group(\"code\"):\n            return hit.group(0)\n", "        if hit.group(\"code\"):\n            body, block = hit.group(\"code\"), None\n"),
    ("a list that starts further on starts at one", H, "if numbered and numbered.group(1) != \"1\":", "if False:"),
    ("the rule under a table's head is a row", H, "if out and out[-1][0] == \"table\" and len(out[-1][1]) == 1 and all(", "if False and all("),
    ("plain words keep their marks", H, "+ BOLD.sub(r\"\\1\", one[\"text\"]) for one", "+ one[\"text\"] for one"),
    ("anything handed over is a piece", H, "if isinstance(text, str) and text.strip():", "if text:"),
    ("every part starts a new page", H, "{\" class=new\" if one[\"head\"] else \"\"}", " class=new"),
    ("a page number is guessed", H, "        if found is None:\n            return []\n", "        if found is None:\n            found = at\n"),
    ("a question named in the middle of a page starts there", H, "if texts[page].startswith(plain(head))), None)", "if plain(head) in texts[page]), None)"),
    ("the printing browser can reach any site", H, "\"--host-resolver-rules=MAP * ~NOTFOUND\", ", ""),
    ("whatever came back is the PDF", H, "            if not raw.startswith(b\"%PDF\"):\n                return False\n", ""),
    ("a number alone is a formula", H, "        if hit.group(\"line\") and A_NUMBER.fullmatch(body):\n            return body\n", ""),
    # ---- how it stands
    ("a place that can't say says nothing is in", H, "    elif line.get(\"tells\"):\n        said += \" Nothing", "    else:\n        said += \" Nothing"),
    ("as many times as you like, of a place that doesn't say", H, "    elif sure and not over:", "    elif not over:"),
    ("one that is shut can still be handed in", H, "    if until and until < now:\n", "    if False:\n"),
    ("tries used up are not said", H, "    if tries and used >= tries:\n", "    if False:\n"),
    ("late isn't said", H, "        said += \", marked late\" if over else \"\"\n", ""),
    ("a day with no time gets one", H, "return name if day or when.tzinfo is None else", "return name if False else"),
    # ---- where it is handed in
    ("an exam can be handed in", C, "if not row or row.get(\"sort\") != sorts.TO_HAND_IN or", "if not row or"),
    ("a quiz's page takes an answer from Noir", WHOLE, "if set(takes) & set(types)] if kind != \"quiz\" else []", "if set(takes) & set(types)]"),
    ("a place that takes nothing hides why", WHOLE, "\"ways\": ways, \"why\": why,", "\"ways\": ways, \"why\": \"\","),
    ("a PDF is offered where none is taken", WHOLE, "\"pdf\": not kinds or \"pdf\" in kinds,", "\"pdf\": True,"),
    ("extra tries are forgotten", WHOLE, "tries + number(mine.get(\"extra\")) if tries else 0", "tries"),
    ("a discussion's page is told to open a box", WHOLE, "f\"{link}#submit\" if link and kind == \"assignment\" else link,", "f\"{link}#submit\","),
    ("one that is only over is said to be locked", WHOLE, "is True and not (lock and lock < datetime.now(timezone.utc)):", "is True:"),
    ("the place that only points elsewhere comes first", C, "        lines.sort(key=lambda line: not line[\"ways\"])\n", "        lines.sort(key=lambda line: bool(line[\"ways\"]))\n"),
    ("the other place isn't looked at again", C, "            elif line[\"tells\"]:\n                threading", "            elif False:\n                threading"),
    # ---- the press
    ("a shut one is opened", H, "        if held:\n            return {\"ok\": False, \"why\": held}\n", ""),
    ("nothing can be handed in", H, "        if way != OWN_FILE and not pieces:\n            return {\"ok\": False, \"why\": NOTHING_TO_GO}\n", ""),
    ("a file that is gone is handed in", H, "        if file is not None and not file.is_file():\n            return {\"ok\": False, \"why\": FILE_GONE}\n", ""),
    ("a page that didn't open counts as opened", H, "        if how == \"opened\" and not self._opener(line.get(\"open\") or line[\"link\"]):\n            return {\"ok\": False, \"why\": NOT_OPENED}\n", "        if how == \"opened\":\n            self._opener(line.get(\"open\") or line[\"link\"])\n"),
    ("the page opens twice with the helper", H, "        if how == \"opened\" and not self._opener(", "        if not self._opener("),
    ("a thing opened twice has two lines", H, "            self._opened = [one for one in self._opened if not set(one[\"ids\"]) & set(ids)]\n", ""),
    ("a practice run opens a page", H, "        if self.practice:\n            return {\"ok\": False, \"why\": PRACTICE}\n        file", "        file"),
    ("the file held open stops the next", H, "                to = folder / f\"{safe_name(title)} ({try_}).pdf\"\n", ""),
    ("a draft a course doesn't allow is handed over", W, "return {\"ok\": False, \"why\": why} if why else own.open(told)", "return own.open(told)"),
    ("their own file is held by the rule too", W, "if told.get(\"way\") != \"own\" else ({}, \"\")", ""),
    # ---- afterwards
    ("one handed in before is this one", H, "                if when is not None and when < since - timedelta(minutes=1) or when is None and one.get(\"was\"):\n                    continue\n", ""),
    ("it is said again at every reading", H, "                if one[\"in\"] or one.get(\"dropped\"):\n                    continue\n                line", "                line"),
    ("it isn't in, said of a reading from before", H, "if read and read > since and now - since", "if now - since"),
    ("it isn't in, said a moment after", H, " and now - since >= timedelta(minutes=WAIT_MINUTES) else", " else"),
    ("a place that can't tell is said to have nothing", H, "if not line or not line.get(\"tells\") or (due", "if not line or (due"),
    ("it is brought up for ever", H, "now - due > timedelta(days=FORGET_DAYS)", "False"),
    ("when Noir saw it is when it was handed in", H, "if one.get('told') is not False else 'Seen there'", "if True else 'Seen there'"),
    ("dropped, it comes back", H, "                    one[\"dropped\"] = True\n", "                    pass\n"),
    ("the place is asked at every glance", H, "if time.monotonic() - self._looked >= BACK_SECONDS or not self._looked:", "if True:"),
    ("once in, it is looked at all the same", H, "                if not mine or mine[\"in\"] or mine.get(\"dropped\"):\n                    return\n", ""),
    ("what arrived isn't noted when the places are read", W, "        self._handing().heard()  #", "        #"),
    # ---- the helper
    ("switched on with no yes", H, "            if on and not (agreed is True or self._fill[\"agreed\"]):", "            if False:"),
    ("on is on, whatever was agreed", H, " and kept[\"fill\"][\"agreed\"]:", ":"),
    ("a discussion is filled", H, "not self.practice and not line.get(\"reply\") and TYPED", "not self.practice and TYPED"),
    ("whoever is signed in is good enough", H, "(\"site\", \"course\", \"assignment\", \"me\")))", "(\"site\", \"course\", \"assignment\")))"),
    ("an older helper is told to fill", H, "status.get(\"there\") and not status.get(\"old\") and", "status.get(\"there\") and"),
    ("a site not let in is filled", H, "any(f\"https://{one['host']}\" == line[\"site\"] for one in status.get(\"sites\") or [])", "True"),
    ("the order is left lying there", H, "        helper.fill(None)\n        return bool", "        return bool"),
    ("an old order is carried out", HOST, "or not lately(one.get(\"at\"), self.clock()):\n            return None", "or False:\n            return None"),
    ("an old look is carried out", HOST, " and lately(one.get(\"at\"), self.clock())]", "]"),
    ("an order taken is told again", HOST, "        if one[\"id\"] in read_json(self.folder / \"filled.json\", {}):\n            return None\n", ""),
    ("a look takes the place of the whole reading", HOST, "        mine.update(groups=[one for one in groups if isinstance(one, dict)], read=self.clock())\n", "        mine.update(groups=[one for one in groups if isinstance(one, dict)], read=self.clock())\n        kept[\"read\"] = self.clock()\n"),
    ("any word of a filling is kept", HOST, " and message.get(\"how\") in HOWS:", ":"),
    ("who was asking isn't kept", HOST, "**({\"me\": str(message[\"me\"])} if A_NUMBER.match(str(message.get(\"me\", \"\"))) else {})}))", "}))"),
    ("orders already given are lost", SIDE, "json.dumps({**asked, \"read\": count", "json.dumps({\"read\": count"),
    ("disconnected, it fills no more", C, "                    if self._fills:  # it still puts answers in hand-in pages: that was a yes of its own\n                        self._helper.set_up()\n", "                    if self._fills:\n"),
    ("switched off, its program is still named", C, "        if not self._by_helper():\n            self._helper.remove()  # the browsers are no longer told of its program\n", ""),
    ("the helper reads where Noir reads another way", C, "        self._helper.let_read(self._by_helper())\n", "        self._helper.let_read(True)\n"),
    ("a look asks for a whole reading", OWN, "    groups = listed(fetch, origin, LISTS[\"groups\"](course), pause)\n    if groups[\"how\"] in STOPS:", "    listed(fetch, origin, LISTS[\"modules\"](course), pause)\n    groups = listed(fetch, origin, LISTS[\"groups\"](course), pause)\n    if groups[\"how\"] in STOPS:"),
    ("a look counts as a reading", OWN, " and (read or files or state != \"read\"):  #", ":  #"),
    ("a look is done again and again", OWN, "                self._looks = [one for one in self._looks if one[1] not in looks]\n", ""),
    ("a list the site won't give empties the course", OWN, "    if groups[\"how\"] == \"ok\":\n        hear({\"type\": \"look\"", "    if True:\n        hear({\"type\": \"look\""),
    ("the helper fills a site it wasn't let into", HELP, " || !secure(site) || !sites[site] || !(await allowed(site)) || !course", " || !secure(site) || !course"),
    ("the helper fills while paused", HELP, "  if (paused || !AN_ORDER.test(id)", "  if (!AN_ORDER.test(id)"),
    ("an order is carried out each time it is told", HELP, "  if (taken.includes(id)) return false;\n", ""),
    ("anybody's page is filled", HELP, "  if (ident(who.data.id) !== user) return end(\"person\");\n", ""),
    ("wherever the tab went is filled", HELP, " || there.pathname.replace(/\\/$/, \"\") !== path) return tell(\"other\");", ") return tell(\"other\");"),
    ("another site's page is filled", HELP, "if (!there || there.origin !== site || ", "if (!there || "),
    ("it doesn't wait for the box", HELP, "    if (how && how !== \"wait\") return end(how);", "    if (how) return end(how);"),
    ("it waits for ever", HELP, "looked < BOX_LOOKS;", "looked < 100000;"),
    ("a page not loaded yet is filled", HELP, "    if (at.status !== \"complete\") continue;\n", ""),
    ("the helper reads all the same", HELP, "  if (!orders.reads) {", "  if (false) {"),
    ("Noir isn't told the page opened", HELP, "  tell(\"opened\");\n", ""),
    ("the page isn't told what was done", HELP, "const end = async (how) => { tell(how); await show(how); };", "const end = async (how) => { tell(how); };"),
    # ---- the page
    ("a draft nobody checked is offered", PAGE, "one.artifact.state === \"approved\");", "true);"),
    ("it is offered where drafts aren't allowed", PAGE, " && versionOf(item) && rules().verdict(item, read || undefined).ok);", " && versionOf(item));"),
    ("what a part rests on goes too", PAGE, "text: part.answer });\n    }", "text: `${part.answer} ${part.rests_on}` });\n    }"),
    ("a post's parts go under headings", PAGE, "head: heads && row.head ? row.name : \"\"", "head: heads ? row.name : \"\""),
    ("a question that needs something holds nothing", PAGE, "if (!part || !part.answer || (part.needs && !mine)) out.holds.push(row);", ""),
    ("one left out goes all the same", PAGE, "if (part && part.left) { out.out.push(row); continue; }", "if (part && part.left) out.out.push(row);"),
    ("an answer written late goes last", PAGE, "    for (const label of labels) {\n", "    for (const label of []) {\n"),
    ("the line on AI holds nothing", PAGE, "wants && sheet.way !== \"own\" ? \"The line on AI first.\" :", "false ? \"\" :"),
    ("their own file waits for the line on AI", PAGE, "if (ways.length && wants && sheet.way !== \"own\") {", "if (ways.length && wants) {"),
    ("the button never waits for the PDF", PAGE, "sheet.go.disabled = Boolean(waits) || sheet.busy;", "sheet.go.disabled = false;"),
    ("the PDF is made at every look", PAGE, "if (!pieces.length || (mine.pdf && mine.pdf.key === key)) return;", "if (!pieces.length) return;"),
    ("only the words are copied", PAGE, "if (what.html && typeof ClipboardItem", "if (false && typeof ClipboardItem"),
    ("a copy that failed is said to be there", PAGE, "catch (again) { return false; }", "catch (again) { return true; }"),
    ("the sheet closes though nothing opened", PAGE, "    if (!got || !got.ok) { mine.wrong =", "    if (!got || !got.ok) { mine.close(); mine.wrong ="),
    ("the file's text is copied and not its place", PAGE, "const what = file ? { text: file, html: \"\" } :", "const what = false ? {} :"),
    ("formulas are pasted by default", PAGE, "got.formulas && ways.includes(\"file\") ? \"file\" : ways[0] || \"\"", "ways[0] || \"\""),
    ("a place that only points elsewhere is a choice", PAGE, "seen.places.filter((one) => waysOf(one).length || one === line);", "seen.places;"),
    ("the filling is asked about for ever", PAGE, "if (got && got.how && got.how !== \"opened\") return;", ""),
    ("the helper is on without the tick", PAGE, "    go.disabled = true;\n    tick", "    tick"),
    ("Settings switches it on with no sheet", PAGE, "if (!fill.on && !fill.agreed) { box.checked = false; return fillSheet(); }", ""),
    ("one ticked done still needs them", PAGE, "item && !due().settled(item) && !item.graded)", "item)"),
    ("one still waiting needs them", PAGE, ".filter((one) => one.state === \"not_in\").map((one) => ({ one,", ".map((one) => ({ one,"),
    ("coming back asks for nothing", PAGE, "take(await side(\"back\")); });", "{} });"),
    ("the open sheet asks the place again at every reading", PAGE, "    if (sheet && sheet.seen) refresh();\n  }\n\n  //", "    if (sheet && sheet.seen) refresh(true);\n  }\n\n  //"),
    ("a checked draft waits again once a question is written", STORE, "    const mine = ownVersion(one);\n    if (at < 0) mine", "    const mine = ownVersion(one);\n    mine.state = \"review\";\n    if (at < 0) mine"),
    ("Noir's version is changed", STORE, "    const mine = ownVersion(one);\n    if (at < 0) mine", "    const mine = one;\n    if (at < 0) mine"),
    ("sent as it is, the words are the user's", STORE, "else if (how === \"as_is\") part.needs = \"\";", "else if (how === \"as_is\") Object.assign(part, { needs: \"\", by: \"you\" });"),
    ("an empty answer is kept", STORE, "    if (how === \"write\" && !words) return", "    if (false) return"),
    ("a checked part can't be put in their own words", COURSE, "can || version.state === \"approved\", read), rules()", "can, read), rules()"),
    ("what is left out isn't said in the draft", COURSE, "      part.left ? el(\"p\", \"part-quiet\", \"Left out: it isn't handed in.\") : null,\n", ""),
    ("Home's count leaves it out", HOME, "rules.length + opened.length + connections().wants();", "rules.length + connections().wants();"),
    ("Home doesn't say it isn't in", HOME, "...opened, ...waiting.map(needRow)", "...waiting.map(needRow)"),
    ("what arrived is no news", CARDS, "return [...window.noir.handing.news(now), ", "return ["),
    ("the sheet isn't told the places were read", CARDS, "    if (window.noir.handing) window.noir.handing.heard();", "    //"),
    ("a draft's formula is shown as code", REVIEW, "const { words: said, held } = reading.formulas(text);", "const { words: said, held } = { words: text, held: [] };"),
    ("a formula in bold is lost", REVIEW, "[el(\"b\", \"\", ...drawn(piece.text))]", "[el(\"b\", \"\", piece.text)]"),
    ("the page takes money for a formula", READING, "if (line !== undefined && !/[\\\\^_={}<>+*/]|^[A-Za-z]$/.test(line)) return whole;", ""),
    ("the helper's steps name a button it hasn't", SIDE, ".get(\"reads\") is False else list(STEPS)", ".get(\"reads\") is None else list(STEPS)"),
    ("a line that is there is asked for again", RULES, "    if (there && (there.wrote ? there.wrote === line : there.answer === line)) return null;", ""),
]

if __name__ == "__main__":
    harness.main()
