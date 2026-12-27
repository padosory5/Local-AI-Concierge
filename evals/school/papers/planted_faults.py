"""Faults planted one at a time in what was built on 24 December 2026: how papers number their questions, a PDF split and cut into
pictures, words nobody can see, the PDF an instructor attached at Gradescope fetched after the user's yes, what one assignment asks
put together, the page that draws it, the pages shown to the Writer, and code's checks. A fault no test catches is a gap in the tests.

    python evals/school/papers/planted_faults.py [log]        # from the repository's top; prints what was caught
    NOIR_DRY=1 python evals/school/papers/planted_faults.py   # only whether each line is there once; nothing is run
    NOIR_ONLY="a label|another" python evals/school/papers/planted_faults.py [log]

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
ALL, WHOLE, SCOPE = "concierge/connections/__init__.py", "concierge/connections/canvas_whole.py", "concierge/connections/gradescope.py"
ASK, PAPER, QUEST, SHAPE = "concierge/connections/asked.py", "concierge/connections/paper.py", "concierge/connections/questions.py", "concierge/connections/shape.py"
DRAFT, PLANS, PAGE, CARDS = "concierge/drafting.py", "concierge/plans.py", WEB + "coursework.js", WEB + "connections.js"
PAPERS, READER = "tests/test_papers.py", "tests/test_workspace_reader.py"
TESTS = {PAPER: [PAPERS], QUEST: [PAPERS, "tests/test_course_reader.py", READER], ASK: [PAPERS, READER], WHOLE: [PAPERS, "tests/test_course_reader.py"], SCOPE: [PAPERS, "tests/test_gradescope_check.py"], ALL: [PAPERS, "tests/test_gradescope_check.py", READER],
         SHAPE: [PAPERS, "tests/test_gradescope_check.py"], DRAFT: ["tests/test_drafting.py"], PLANS: ["tests/test_plans.py"], PAGE: [READER, "tests/test_workspace_drafts.py"], CARDS: [READER, "tests/test_workspace_gradescope.py"]}
WORKERS = 6
FAULTS = [
    # ---- how papers number their questions
    ("any number follows any other", QUEST, "                return other == one + 1 and all(piece <= 1 for piece in now[at + 1:])", "                return other > one"),
    ("a passed-over number starts no question", QUEST, "            taken = marked and now > before and not any(follows(before, other) for other in later)", "            taken = False"),
    ("a wrapped sentence starts a question", QUEST, "            taken = marked and now > before and not any(follows(before, other) for other in later)", "            taken = now > before"),
    ("a first number that leads nowhere is a question", QUEST, "            taken = marked or any(follows(now, other) for other in later)", "            taken = True"),
    ("two kinds that share a number are told by it alone", QUEST, "    same = len(set(numbers)) < len(numbers)\n", "    same = False\n"),
    # ---- a paper read
    ("letters are taken as they were painted", PAPER, "        held.sort(key=lambda one: one[2])\n", ""),
    ("words are told apart by their ink", PAPER, "            last = one[8] if last is None else max(last, one[8])", "            last = one[3] if last is None else max(last, one[3])"),
    ("no words are told apart", PAPER, "WORD_GAP = 0.1 ", "WORD_GAP = 9.0 "),
    ("white words are words of the paper", PAPER, "            pale = solid < 26 or min(red, green, blue) > 235\n", "            pale = False\n"),
    ("tiny words are words of the paper", PAPER, "            (faint if pale or line[3] - line[1] < TINY else out).append(one)", "            (faint if pale else out).append(one)"),
    ("white words on a dark band are hidden", PAPER, "        if light - dark < 40:\n", "        if True:\n"),
    ("hidden words are told of nowhere", PAPER, "            hidden += unseen\n", ""),
    ("a page's foot is part of a question", PAPER, "    lines = [line for page in pages for line in page[\"lines\"] if not line[\"edge\"]]", "    lines = [line for page in pages for line in page[\"lines\"]]"),
    ("a line at the top said once is a heading", PAPER, "            line[\"edge\"] = edge and (beside > 1 or bool(PAGE_NUMBER.match(line[\"text\"])))", "            line[\"edge\"] = edge"),
    ("a page number is a line of the paper", PAPER, "(beside > 1 or bool(PAGE_NUMBER.match(line[\"text\"])))", "(beside > 2)"),
    ("two columns are cut as one", PAPER, "    starts, found = found_on(lines) if not columns else ([], \"\")", "    starts, found = found_on(lines)"),
    ("one column is taken for two", PAPER, "        if min(len(side) for side in sides) >= 8:", "        if True:"),
    ("steps for handing in are questions", PAPER, "        if not whole or steps > asked:\n", "        if not whole:\n"),
    ("numbers that start again end the list", PAPER, "        for start, end in zip([-1, *heads], [*heads, len(lines)]):", "        for start, end in zip([-1], [len(lines)]):"),
    ("a part's name is not said", PAPER, "        told.append((at, f\"{name}, {number}\"[:MAX_LABEL] if name else number))", "        told.append((at, f\"{at}, {number}\"))"),
    ("a part's heading goes with the question before it", PAPER, "    first = [at - 1 if at and SECTION.match(lines[at - 1][\"text\"]) else at for at, _ in starts]", "    first = [at for at, _ in starts]"),
    ("a question's words keep its number", PAPER, "                    line[\"text\"] = _without(line[\"text\"], found)", "                    pass"),
    ("a drawing of a logo's size counts", PAPER, "        if (right - left) * (top - bottom) > 0.04 * width * height:", "        if False:"),
    ("a file of any kind is opened", PAPER, "    if path.suffix.lower() != \".pdf\":\n        return None\n", ""),
    ("a changed file is not read again", PAPER, "    return str(path), told.st_mtime_ns, told.st_size", "    return str(path),"),
    ("a file of any size is read", PAPER, "    if path.stat().st_size > MAX_BYTES:\n        return None\n", ""),
    ("every page is read", PAPER, "        for at in range(min(len(paper), MAX_PAGES)):", "        for at in range(len(paper)):"),
    # ---- pictures
    ("a cut goes through what stands above the words", PAPER, "        if _blank(row_of, at - step):", "        if True:"),
    ("a cut never goes up", PAPER, "    for step in range(int(16 * SCALE)):", "    for step in range(1):"),
    ("a question's picture runs to the page's end", PAPER, "            bottom = _cut(grey, end[1] * SCALE, height) if number == end[0] and end[1] is not None else", "            bottom = height if number == end[0] and end[1] is not None else"),
    ("a question's picture begins at the page's top", PAPER, "            top = _cut(grey, start[1] * SCALE, height) if number == start[0] and start[1] else int(head)", "            top = int(head)"),
    ("each picture is as wide as its own ink", PAPER, "            left = min(sheet[\"left\"] * SCALE, box[0]) - EDGE * SCALE\n            right = max(sheet[\"right\"] * SCALE, box[2]) + EDGE * SCALE", "            left = box[0] - EDGE * SCALE\n            right = box[2] + EDGE * SCALE"),
    ("a page's foot is in the picture", PAPER, "else _cut(grey, foot, height) if foot < height else height", "else height"),
    ("a page's heading is in the picture", PAPER, " and start[1] else int(head)", " and start[1] else 0"),
    ("a drawing in colour is kept in greys", PAPER, "    (grey if plain else picture).save(held, \"PNG\", optimize=True)", "    grey.save(held, \"PNG\", optimize=True)"),
    ("a piece the paper hasn't got breaks it", PAPER, "    except Exception:\n        return []\n\n\ndef shown", "    except ZeroDivisionError:\n        return []\n\n\ndef shown"),
    # ---- what one assignment asks, put together
    ("a scan is said to be read", ASK, "\"state\": \"read\" if sheet[\"words\"] else SCANNED", "\"state\": \"read\""),
    ("the user's word on a paper is not heard", ASK, "    parts = split(sheet, 0) if sheet[\"found\"] and not whole else", "    parts = split(sheet, 0) if sheet[\"found\"] else"),
    ("a second paper's pictures are the first's", ASK, "\"pic\": f\"{int(block['pic'].split('/')[0]) + by}/", "\"pic\": f\"{int(block['pic'].split('/')[0])}/"),
    ("a second paper's whole is the first's", ASK, "\"pic\": f\"{int(each['pic'].split('/')[0]) + by}/all\"", "\"pic\": f\"{int(each['pic'].split('/')[0])}/all\""),
    ("the same file is listed twice", ASK, "        files += [each for each in mine if not each.get(\"path\") or str(Path(each[\"path\"])).lower() not in had]", "        files += mine"),
    ("the PDF's questions take the page's place", ASK, "    if asks is not None and asks is not lead:\n        out.update(intro=[*body(lead), *asks[\"intro\"]]", "    if asks is not None and asks is not lead:\n        out.update(intro=[*asks[\"intro\"]]"),
    ("where the page is empty nothing else is shown", ASK, "    elif not lead[\"found\"] and not body(lead):", "    elif False:"),
    ("only the first place's hidden words are shown", ASK, "\"hidden\": list(dict.fromkeys(line for one in moved for line in one[\"hidden\"]))}", "\"hidden\": lead[\"hidden\"]}"),
    ("a PDF's hidden words are not told", ASK, "hidden=list(sheet[\"hidden\"]), **more)", "**more)"),
    ("a linked PDF's hidden words are not told", WHOLE, "[*markup.hidden_in(read), *[line for each in files if each.get(\"_sheet\") for line in each[\"_sheet\"][\"hidden\"]]]", "markup.hidden_in(read)"),
    ("a linked PDF is shown as words", WHOLE, "        sheet = paper.read(line.get(\"path\")) if line[\"state\"] in (\"read\", \"unreadable\") else None", "        sheet = None"),
    ("a PDF's words are said again beside it", WHOLE, "        text = instructions(handed, ref, got, {each[\"path\"] for each in papers})", "        text = instructions(handed, ref, got)"),
    # ---- the PDF at Gradescope
    ("a PDF at any address is taken", SCOPE, "    if \"@\" in parts.netloc or parts.fragment or not (stand_in or (parts.scheme == \"https\" and port is None and STORE_HOST.fullmatch(host))):", "    if False:"),
    ("a PDF over plain http is taken", SCOPE, "(parts.scheme == \"https\" and port is None and STORE_HOST.fullmatch(host))", "(port is None and STORE_HOST.fullmatch(host))"),
    ("a store of a like name is taken", SCOPE, "STORE_HOST.fullmatch(host)", "STORE_HOST.match(host)"),
    ("a dialog that holds two forms says whose PDF it is", SCOPE, "            if len([one for one in box.walk() if one.tag == \"form\"]) > 1:\n                break", "            if False:\n                break"),
    ("the dialogs are not looked in", SCOPE, " or dialogs.get(work) or \"\")))", " or \"\")))"),
    ("what is no PDF is kept", SCOPE, "    if b\"%PDF-\" not in held[:1024]:\n", "    if False:\n"),
    ("a refused PDF is kept", SCOPE, "    if code != 200:\n        raise ConnectionProblem(NO_PAPER.format(why=f\"it answered {code}\"))\n", ""),
    ("a PDF of any size is kept", SCOPE, "    if len(held) > MAX_PAPER_BYTES:\n        raise ConnectionProblem(NO_PAPER.format(why=\"it is too large\"))\n", ""),
    ("the sign-in goes along to the store", SCOPE, "    headers = {\"User-Agent\": USER_AGENT, \"Accept\": \"application/pdf\"}", "    headers = {\"User-Agent\": USER_AGENT, \"Accept\": \"application/pdf\", \"Cookie\": \"_gradescope_session=made-up-session-7f3a\"}"),
    ("PDFs are fetched before the user's yes", ALL, "            if not one or not way or not way.consent or self._grew(way, one):\n                return\n", "            if not one or not way or not way.consent:\n                return\n"),
    ("a yes of before covers what was added since", ALL, "        kept = one.get(\"terms_agreed\", 1)\n", "        kept = one.get(\"terms_agreed\", 99)\n"),
    ("the user's yes is not kept", ALL, "            one[\"terms_agreed\"] = way.consent.terms\n            self._write_file()\n        self.check(place.key, asked=True)", "            self._write_file()\n        self.check(place.key, asked=True)"),
    ("a yes brings nothing in now", ALL, "            self._write_file()\n        self.check(place.key, asked=True)\n        return {\"ok\": True, \"listing\": self.listing()}\n\n    # ------------------------------------------------------------ a place's own courses", "            self._write_file()\n        return {\"ok\": True, \"listing\": self.listing()}\n\n    # ------------------------------------------------------------ a place's own courses"),
    ("the PDF of work handed in is fetched", ALL, " and item[\"state\"] not in (HANDED_IN, EXCUSED, DONE) and _day(item) >= first", " and _day(item) >= first"),
    ("the PDF of work long past is fetched", ALL, " and item[\"state\"] not in (HANDED_IN, EXCUSED, DONE) and _day(item) >= first", " and item[\"state\"] not in (HANDED_IN, EXCUSED, DONE)"),
    ("a PDF is fetched at every check", ALL, "                  and not (had.get(told[\"key\"], {}).get(\"file\") and had[told[\"key\"]].get(\"mark\") == told[\"mark\"] and Path(had[told[\"key\"]][\"file\"]).is_file())]", "                  ]"),
    ("a changed PDF is not fetched again", ALL, " and had[told[\"key\"]].get(\"mark\") == told[\"mark\"] and Path", " and Path"),
    ("every PDF is fetched at one check", ALL, "        for told in wanted[:PAPERS_MOST]:", "        for told in wanted:"),
    ("the furthest off is fetched first", ALL, "        wanted.sort(key=lambda told: _by(due[told[\"key\"]]))  # what is due soonest first", "        wanted.sort(key=lambda told: -_by(due[told[\"key\"]]))"),
    ("the old PDF goes when the new one can't be fetched", ALL, "            if line.get(\"why\") and had.get(told[\"key\"], {}).get(\"file\"):\n                continue", "            if False:\n                continue"),
    ("a PDF is kept after the user signed out", ALL, "                if now is None or now.get(\"since\") != since:\n                    return  # disconnected, or signed in again, while it was fetched\n                kept = now.setdefault", "                now = now if now is not None else self._state.setdefault(place.key, one)\n                kept = now.setdefault"),
    ("the PDF's address is kept", ALL, "            line = {\"name\": told[\"name\"], \"mark\": told[\"mark\"], \"course\": told[\"course\"], \"when\": moment(self._now())}", "            line = {\"name\": told[\"name\"], \"mark\": told[\"url\"], \"course\": told[\"course\"], \"when\": moment(self._now())}"),
    ("why it couldn't be fetched is not said", ALL, "            elif line.get(\"why\") and not late:\n                late, tried = line[\"why\"], (place, item, line)\n", ""),
    ("the page can have any piece of any file", ALL, "            pics[name] = paper.shown(papers[int(at)][\"path\"], piece) if at.isdigit() and int(at) < len(papers) else []", "            pics[name] = paper.shown(papers[min(int(at), len(papers) - 1)][\"path\"], piece) if at.isdigit() and papers else []"),
    ("a PDF the user added is said twice", ALL, " and str(one.get(\"path\") or \"\") not in paths]", "]"),
    ("a PDF is not brought for a task", ALL, "            if found and found[2].get(\"file\") and paper.read(found[2][\"file\"]):\n                things.append", "            if False:\n                things.append"),
    ("a practice run fetches", ALL, "                if self.practice:\n                    made = place.practice_paper(told[\"url\"]) if place.practice_paper else None", "                if False:\n                    made = None"),
    # ---- the page
    ("the pictures are asked for one by one", PAGE, "      if (held.want.length === 1) Promise.resolve().then(() => fetchPieces(at, held));", "      fetchPieces(at, held);"),
    ("the pictures are asked for at every draw", PAGE, "    if (!(block.pic in held.got)) {", "    if (!Array.isArray(held.got[block.pic]) && !(held.got[block.pic] && held.got[block.pic].cls)) {"),
    ("a picture is made again at every draw", PAGE, "      held.got[block.pic] = el(\"div\", \"site-paper\", ...got.map(", "      return el(\"div\", \"site-paper\", ...got.map("),
    ("where no picture comes nothing is shown", PAGE, "    if (got === false) return instead();", "    if (got === false) return el(\"div\", \"\");"),
    ("a picture has no words with it", PAGE, "alt: nth ? \"The rest of it, on the PDF's next page\" : words || \"A page of the PDF\"", "alt: \"\""),
    ("a pictured question says its number twice", PAGE, "one.label && !onPaper(one) ? el(\"span\", \"cw-qn\"", "one.label ? el(\"span\", \"cw-qn\""),
    ("every page is offered though its questions are shown", PAGE, "    const all = file.pic && !(read.from === file.name && read.found) && body(read)", "    const all = file.pic && body(read)"),
    ("Show its pages shows nothing", PAGE, "pagesOpen[key] = !pagesOpen[key]; app().render(); }", "app().render(); }"),
    ("where the PDF is from is not said", PAGE, "      read.from_place ? el(\"p\", \"part-quiet\",", "      false ? el(\"p\", \"part-quiet\","),
    ("a PDF that couldn't be fetched is said to be nothing", PAGE, "read.late ? null : el(\"p\", \"part-quiet\", `${read.place} has no instructions", "el(\"p\", \"part-quiet\", `${read.place} has no instructions"),
    ("why it couldn't be fetched is not drawn", PAGE, "      read.late ? el(\"p\", \"part-quiet bad\", read.late) : null,\n", ""),
    ("the yes doesn't say pages go as pictures", PAGE, "${papers.length ? ` The pages of ${names(papers)} go as pictures too, so its formulas and drawings are seen.` : \"\"}", ""),
    ("the PDF is not brought in for a draft", PAGE, "    if (papersOf(read).length) return bringPapers(item, space);\n", ""),
    ("a PDF is brought again at each draft", PAGE, "      for (const one of fresh.filter((each) => !held.some((other) => same(each, other)))) {", "      for (const one of fresh) {"),
    ("a brought PDF is called the user's", PAGE, ".filter((one) => !(one.from && above.has(one.where)));", ";"),
    ("the offer is made on every assignment", PAGE, ".filter((one) => at.has(one.key)).map((one) => places().grown(one))", ".map((one) => places().grown(one))"),
    ("the offer is made where the questions are shown", PAGE, "    const grew = read && read.found ? [] :", "    const grew ="),
    ("a row's draft is said at length", PAGE, "SHORTLY[made] || made)", "made)"),
    ("an answer goes by its number alone", PAGE, "    if (known) return known;\n", ""),
    ("Home doesn't offer to bring PDFs in", CARDS, "      ...(course ? [] : told.connections.map(grown).filter(Boolean)),\n", ""),
    ("the card doesn't offer to bring PDFs in", CARDS, "      grown(one), ...courseLines(one), ...signing(one),", "      ...courseLines(one), ...signing(one),"),
    ("the card doesn't say what was brought in", CARDS, "      state.papers === undefined || state.grew ? null : fact(\"PDFs brought in\"", "      true ? null : fact(\"PDFs brought in\""),
    ("with none to bring in the card says nothing", CARDS, "shown on Assignments` : NONE_YET),", "shown on Assignments` : \"\"),"),
    ("what came of the press is not said", CARDS, "        toast(now.papers ? `Brought in", "        (() => {})(now.papers ? `Brought in"),
    ("the yes is not handed over", CARDS, "      const done = await api().agree_place(one.key);\n", "      const done = { ok: true };\n"),
    # ---- the Writer, shown the pages
    ("the pages are not sent", DRAFT, "**({\"images\": [one for _, one in got[\"pages\"]]} if got[\"pages\"] else {})}]", "}]"),
    ("a model that can't see is sent pages", DRAFT, " if getattr(run.writer, \"sees\", False) else []\n", "\n"),
    ("every page of a long paper goes", DRAFT, "MOST_PAGES - len(shown_pages))", "99)"),
    ("pages take no room", DRAFT, "        used += PAGE_TOKENS * len(pages)\n", ""),
    ("a paper cut short is not said", DRAFT, "        if pages and len(pages) < total:\n", "        if False:\n"),
    ("a scan's figures are called made up", DRAFT, "        if loose and not unseen:\n", "        if loose:\n"),
    ("that code can't check a picture is not said", DRAFT, "        flag(\"\", \"pictures\", CANT_CHECK", "        (lambda *a: None)(\"\", \"pictures\", CANT_CHECK"),
    ("a scan nobody can be shown is drafted from", DRAFT, "            if not whole and not pages:\n                raise execution._Cant(NO_WORDS.format(name=name))\n", ""),
    ("that pages went is not on the record", DRAFT, "as pictures\"] if got[\"pages\"] else [])", "as pictures\"] if False else [])"),
    ("the Writer isn't told of its pages", DRAFT, "    if pages:  # whose", "    if False:  # whose"),
    ("a PDF's words are read in painted order", DRAFT, "                whole = sheet[\"text\"].strip() if sheet and sheet[\"words\"] and not sheet[\"columns\"] and not sheet[\"more\"] else _whole(Path(where))", "                whole = _whole(Path(where))"),
    ("a missing question of the paper is not flagged", DRAFT, "        for label in [label for label in labels if label not in had]:", "        for label in []:"),
    ("labels with commas run together", DRAFT, "\"; \".join(labels) if any(\",\" in one for one in labels) else", "\", \".join(labels) if any(\",\" in one for one in labels) else"),
    # ---- code's checks
    ("a power is not read", DRAFT, "            value **= POWERS[tokens[place[0]]]\n", ""),
    ("a unit's prefix makes a sum wrong", DRAFT, " or (units and any(near(says, by) for by in PREFIXES))", ""),
    ("a sum a thousand times off is right with no unit", DRAFT, "(units and any(near(says, by) for by in PREFIXES))", "any(near(says, by) for by in PREFIXES)"),
    ("about equal is not read", DRAFT, "        pieces, signs = EQUALS.split(line), EQUALS.findall(line)", "        pieces, signs = line.split(\"=\"), [\"=\"] * line.count(\"=\")"),
    ("about equal allows no rounding", DRAFT, "            close = max(CLOSE, min(0.05, 0.5 * last / abs(says))) if sign != \"=\" and says else CLOSE", "            close = CLOSE"),
    ("a list of results is called made up", DRAFT, "            out |= {plain(number) for number in execution.A_NUMBER.findall(listed.group(0) if listed else \"\")}\n", ""),
    ("what a function comes to is called made up", DRAFT, "            if A_FUNCTION.search(line):\n", "            if False:\n"),
    ("spelled-out line breaks stay", DRAFT, "        if \"\\n\" not in answer and \"\\\\n\" in answer:\n", "        if False:\n"),
    ("LaTeX is broken by line breaks", DRAFT, "re.sub(r\"\\\\n(?![a-z])\"", "re.sub(r\"\\\\n\""),
    # ---- the plans' apps
    ("Codex is given no picture", PLANS, "                shown += [\"-i\", str(place)]\n", ""),
    ("Claude Code is not told pictures come", PLANS, "        if pictures:\n            command += [\"--input-format\", \"stream-json\"]", "        if False:\n            command += [\"--input-format\", \"stream-json\"]"),
    ("Claude Code is given the words alone", PLANS, "{\"type\": \"text\", \"text\": prompt}, *shown]", "{\"type\": \"text\", \"text\": prompt}]"),
    ("asked again in words, the pictures are left out", PLANS, "{IN_WORDS}\\n{json.dumps(schema)}\", None, pictures)", "{IN_WORDS}\\n{json.dumps(schema)}\", None)"),
    ("any number of pictures goes", PLANS, " if isinstance(one, str) and one][:MOST_PICTURES]", " if isinstance(one, str) and one]"),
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
        for name in ("concierge", "tests", "evals/school/papers", "evals/school/plan-compare"):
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
