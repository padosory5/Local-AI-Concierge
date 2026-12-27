"""Faults planted one at a time in "How you write" (built 25 December 2026): what code reads of a change, what is kept, what goes with a
draft, the two drafts to choose between, what a place read whole hands on of what someone typed there, and the pages. A fault no test
catches is a gap in the tests. The harness is the lectures build's: the repository itself is never changed.

    python evals/school/how-you-write/planted_faults.py [log]     # from the repository's top"""
import importlib.util
import shutil
import types
from pathlib import Path

spec = importlib.util.spec_from_file_location("harness", Path(__file__).parents[1] / "lectures" / "planted_faults.py")
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


def copytree(name, to, **more):
    """The harness's copy, and with it what the tests read of evals/: the made-up changes, and the made-up homework of tests/test_drafting.py."""
    if str(name) == "tests":
        (Path(to).parent / "evals/school/papers").mkdir(parents=True)
        for paper in Path("evals/school/papers").glob("*.pdf"):
            shutil.copy(paper, Path(to).parent / "evals/school/papers" / paper.name)
        shutil.copytree("evals/school/how-you-write", Path(to).parent / "evals/school/how-you-write", ignore=shutil.ignore_patterns("*.png", "__pycache__"))
    return shutil.copytree(name, to, **more)


harness.shutil = types.SimpleNamespace(copytree=copytree, ignore_patterns=shutil.ignore_patterns, rmtree=shutil.rmtree)

WEB = "concierge/ui/workspace/web/"
R, D, W, C = "concierge/writing.py", "concierge/drafting.py", "concierge/ui/workspace/__init__.py", "concierge/connections/__init__.py"
WHOLE, SHAPE, CANVAS = "concierge/connections/canvas_whole.py", "concierge/connections/shape.py", "concierge/connections/canvas.py"
OWN, HELP, HOST, BACK = "concierge/browser/own.py", "concierge/browser/__init__.py", "concierge/browser/host.py", "concierge/browser/extension/background.js"
PAGE, STORE, COURSE, CARDS, APP, KIT = WEB + "writing.js", WEB + "store.js", WEB + "coursework.js", WEB + "connections.js", WEB + "app.js", WEB + "kit.js"
ENGINE, DRAWN, DRAFTS, BROWSER, NOIRS = "tests/test_writing.py", "tests/test_workspace_writing.py", "tests/test_drafting.py", "tests/test_own_browser.py", "tests/test_browser_helper.py"
harness.TESTS = {R: [ENGINE, DRAFTS], D: [DRAFTS, ENGINE], W: [ENGINE], C: [ENGINE, NOIRS, BROWSER], WHOLE: [ENGINE], SHAPE: [ENGINE, NOIRS, BROWSER], CANVAS: [ENGINE, NOIRS, BROWSER],
                 OWN: [BROWSER, ENGINE], HELP: [NOIRS, ENGINE], HOST: [NOIRS], BACK: [NOIRS, BROWSER], PAGE: [DRAWN], STORE: [DRAWN], COURSE: [DRAWN], CARDS: [DRAWN], APP: ["tests/test_workspace_ask_first.py", DRAWN], KIT: [DRAWN]}
harness.FAULTS = [
    # ---- what one change says
    ("pasted text teaches", R, "    if pasted or not before.strip()", "    if not before.strip()"),
    ("a part cleared teaches", R, " or not after.strip():", ":"),
    ("a typo put right is a word taken out", R, " and not near(one)]", "]"),
    ("the assignment's own subject is a word taken out", R, " and one not in subject", ""),
    ("a name put right is a word taken out", R, " and one not in names", ""),
    ("a short word is a word taken out", R, "LEAST_LETTERS = 6 ", "LEAST_LETTERS = 3 "),
    ("a contraction is a word taken out", R, " and \"'\" not in one and", " and"),
    ("a joining word is a word taken out", R, " and one not in LEAN and", " and"),
    ("a corrected number teaches", R, "        return []  # a few words changed", "        pass  # a few words changed"),
    ("a whole part written anew teaches every word it lacks", R, " if stands >= STANDS * len(first) else []", ""),
    ("no word is ever taken out", R, "STANDS = 0.3 ", "STANDS = 0.99 "),
    ("sentence length counts in worked sums", R, " and not WORKED.search(before + after):", ":"),
    ("a list written out counts as sentence length", R, " and was[\"lists\"] == now[\"lists\"] and", " and"),
    ("a slightly shorter sentence counts", R, "now[\"each\"] <= 0.8 * was[\"each\"]", "now[\"each\"] <= 0.99 * was[\"each\"]"),
    ("short forms are never seen", R, "leans >= 0.5 and now[\"short\"] >= 2", "leans >= 1.5 and now[\"short\"] >= 2"),
    ("one word written out is a habit", R, "leans <= -0.5 and now[\"full\"] >= 2", "leans <= -0.5 and now[\"full\"] >= 1"),
    ("the unit of a number is a word", R, "WORD.findall(UNIT.sub(\"\", text or \"\"))", "WORD.findall(text or \"\")"),
    ("an answer moved to the front goes unseen", R, "if last and last <= set(", "if False and last <= set("),
    ("a request about one place is a habit", R, " or ONE_PLACE.search(said):", ":"),
    ("a long request is a habit", R, "len(said.split()) > ASKED_WORDS or", "False or"),
    ("a request turned round is read the wrong way", R, " and not TURNED.search(said) else", " else"),
    ("a request about two things is read as one", R, "return found[0] if len(found) == 1 and", "return found[0] if found and"),
    # ---- what is learned
    ("once is a habit", R, "TIMES = 2", "TIMES = 1"),
    ("a word taken out twice in one draft is a habit", R, "if not key.startswith(\"out:\") or all(each[\"draft\"] != one[\"draft\"] for each in had):", "if True:"),
    ("a request made twice of one draft is a habit", R, "            if all(each[\"draft\"] != one[\"draft\"] for each in had):\n", "            if True:\n"),
    ("opposite changes don't cancel", R, "len(had) - len(seen.get(OPPOSITE.get(key, \"\"), []))", "len(had)"),
    ("Not me is forgotten", R, " and key not in self._kept[\"refused\"]\n", "\n"),
    ("a word their own work uses is one they avoid", R, "                       and not (key.startswith(\"out:\") and key[4:] in own)}", "                       }"),
    ("the same change handed over again is another", R, "(kept and kept[\"mark\"] == mark) or f", "False or f"),
    ("what was forgotten is learned again", R, " or f\"{ident}@{mark}\" in self._kept[\"past\"]:", ":"),
    ("a forgotten request is learned again", R, " and ident not in self._kept[\"past\"]:", ":"),
    ("a change put back goes on teaching", R, "                    self._kept[\"changes\"].pop(ident, None)  #", "                    pass  #"),
    ("the habit is said under the first change", R, "\"at\": had[TIMES - 1][\"id\"], \"picked\": picked", "\"at\": had[0][\"id\"], \"picked\": picked"),
    ("a word's habit is said under the first change", R, "\"at\": ids[TIMES - 1]", "\"at\": ids[0]"),
    ("anything can be refused", R, "isinstance(key, str) and (key in HABITS or key.startswith((\"out:\", \"told:\"))) and", "isinstance(key, str) and"),
    # ---- their own work
    ("a line of a few words is offered", R, "            if count(one[\"text\"]) >= LEAST_WORDS:\n", "            if True:\n"),
    ("the page is handed what was typed whole", R, "\"starts\": self._starts(one[\"text\"]), \"had\"", "\"starts\": one[\"text\"], \"had\""),
    ("a short piece is kept", R, "                if count(piece[\"text\"]) < LEAST_WORDS:", "                if False:"),
    ("nothing ticked is said to be kept", R, "            if not made and not kept:", "            if False:"),
    ("more and more pieces are kept", R, "            if len(kept) + len(made) > MOST_PIECES:", "            if False:"),
    ("a piece ticked again is there twice", R, " if one[\"id\"] not in {piece[\"id\"] for piece in made}]", "]"),
    ("with its last piece gone it stays on", R, "                self._kept.update(on=False, chose=\"\")", "                pass"),
    ("switching on works with no piece", R, "self._kept[\"on\"] = bool(self._kept[\"pieces\"])", "self._kept[\"on\"] = True"),
    ("forgetting keeps the pieces", R, "\"chose\": \"\", \"pieces\": [], \"changes\": {}", "\"chose\": \"\", \"pieces\": self._kept[\"pieces\"], \"changes\": {}"),
    ("a file changed by hand stops Noir", R, "        pieces = [self._piece(", "        pieces = [] if not found.get(\"pieces\") else list(found[\"pieces\"]) and [self._piece("),
    ("what is kept is gone at a restart", R, "        found = read_json(self._path, {}) if self._path else {}", "        found = {}"),
    # ---- what goes with a draft
    ("switched off, it goes along all the same", R, "            if not kept[\"use\"]:\n                return None\n", ""),
    ("pieces go before they were compared", R, " if not same(one)] if kept[\"on\"] else []", " if not same(one)]"),
    ("their answer to the very thing goes along", R, "        same = lambda one: one[\"id\"] == thing or", "        same = lambda one: False or"),
    ("their answer of the same name goes along", R, " or bool(title and one[\"name\"] == title and one[\"course\"] == course)  #", "  #"),
    ("its own course's pieces don't come first", R, "key=lambda one: not course or one[\"course\"] != course)", "key=lambda one: 0)"),
    ("pieces go with a problem set", R, "    if not is_prose(title, asks):\n        return []\n", ""),
    ("a piece in another alphabet goes along", R, " if not letters or _script(one[\"text\"]) == letters][:MOST_SENT]", "][:MOST_SENT]"),
    ("every piece goes along", R, "== letters][:MOST_SENT]\n\n", "== letters]\n\n"),
    ("a piece goes whole however long", R, "    if count(text) <= most:\n        return text\n", "    if True:\n        return text\n"),
    ("a piece is cut in the middle of a sentence", R, "    return cut[:ends[-1]] if ends and ends[-1] > len(cut) / 2 else cut", "    return cut"),
    ("words copied from a piece go unseen", R, "        shared = (theirs & runs_of(one[\"text\"])) - open_to_all", "        shared = set()"),
    ("the assignment's own words count as copied", R, " - open_to_all\n        found", "\n        found"),
    # ---- the two drafts
    ("the one with their work always comes first", R, "        random.SystemRandom().shuffle(order)\n", ""),
    ("the page is told which is which", R, "return {\"ok\": True, \"why\": \"\", \"pair\": self._pair[\"id\"]", "return {\"ok\": True, \"why\": \"\", \"order\": order, \"pair\": self._pair[\"id\"]"),
    ("both are made with their work", R, "voice = sent if which == WITH else {**sent, \"pieces\": []}", "voice = sent"),
    ("the habits go with one of the two", R, "else {**sent, \"pieces\": []}", "else {}"),
    ("picking either switches it on", R, "on=chose == WITH)", "on=True)"),
    ("not being able to tell counts as the first", R, " if pick in (\"first\", \"second\") else CANT_TELL", " if pick in (\"first\", \"second\") else WITH"),
    ("an old pair can be chosen from", R, "if not self._pair or self._pair[\"id\"] != pair:", "if not self._pair:"),
    ("a pair can be chosen from twice", R, "            self._pair = None\n            self._kept.update(chose", "            self._kept.update(chose"),
    ("their own answer goes with the thing it answers", R, "for one in pieces if one[\"id\"] != thing and _script", "for one in pieces if _script"),
    ("instructions that lean on a reading are used", R, " and not NEEDS_MORE.search(one[\"asks\"]) and", " and"),
    ("instructions of a few words are used", R, "count(one.get(\"asks\")) >= LEAST_ASKED and", "True and"),
    ("an answer that came back empty is shown", R, "        if not all(str(one).strip() for one in got.values()):", "        if False:"),
    ("a stopped pair is shown", R, "        if stopped.is_set():\n            return", "        if False:\n            return"),
    ("why the plan can't be used isn't said", R, "            return {\"ok\": False, \"why\": state[\"why\"]}", "            return {\"ok\": False, \"why\": \"\"}"),
    ("a practice run asks a plan", R, "        if self.practice:\n            return self._shown", "        if False:\n            return self._shown"),
    # ---- in a draft
    ("the Writer isn't told what the samples are for", D, "(TONE if voice.get(\"pieces\") else \"\")", "\"\""),
    ("the Writer is told of samples it hasn't got", D, "(TONE if voice.get(\"pieces\") else \"\")", "TONE"),
    ("the Writer isn't told the habits", D, " if voice.get(\"habits\") else \"\")\n\n\ndef stages", " if False else \"\")\n\n\ndef stages"),
    ("the pieces are named nowhere in what was sent", D, "*[f\"{one['name']} (written by you)\" for one in voice[\"pieces\"]],", ""),
    ("the habits are named nowhere in what was sent", D, "*([\"the changes you keep making\"] if voice[\"habits\"] else []),", ""),
    ("it isn't said that a draft goes by them", D, "    if voice[\"pieces\"] or voice[\"habits\"]:\n        what", "    if False:\n        what"),
    ("a draft says nothing of what it followed", D, " if voice[\"pieces\"] or voice[\"habits\"] else {})}", " if False else {})}"),
    ("the pieces aren't chosen by what it asks", D, "voice[\"pieces\"] = writing.fitting(voice[\"pieces\"],", "voice[\"pieces\"] = (lambda all, *more: all)(voice[\"pieces\"],"),
    ("the student's own part is said to copy them", D, "        if part.get(\"by\") in (YOURS, CHANGED):\n            continue\n        found = writing", "        found = writing"),
    ("a word they keep taking out goes unseen", D, "if word in had and word not in open_to_all]", "if False]"),
    ("the assignment's own word is flagged", D, "if word in had and word not in open_to_all]", "if word in had]"),
    ("a share told in words is a figure made up", D, "for a, b in A_SHARE.findall(basis) if 0 < int(a) < int(b)}", "for a, b in []}"),
    ("the rest of a share is a figure made up", D, "for each in (share, 1 - share)]", "for each in (share,)]"),
    ("any figure is taken for a share", D, "abs(each - own[plain]) <= 0.5 *", "abs(each - own[plain]) <= 50 *"),
    ("a quote mark escaped twice is shown so", D, "part[\"answer\"].strip().replace('\\\\\"', '\"')", "part[\"answer\"].strip()"),
    ("a quoted line is cut in the middle of a word", D, "line[:QUOTED].rsplit(\" \", 1)[0].rstrip(\" ,;:\")", "line[:QUOTED]"),
    # ---- the app's side
    ("a page can put a voice in a draft", W, "if key != \"voice\"}", "}"),
    ("nothing of it goes with a draft", W, "**({\"voice\": voice} if voice else {})", ""),
    ("trouble with it stops the draft", W, "        except Exception:  # noqa: BLE001 - a draft is worth more than its voice\n", "        except KeyError:\n"),
    ("a practice run writes a file", W, "Writing(None, self._models(), self._places().typed, practice=True)", "Writing(saved_path().parent / 'writing.json', self._models(), self._places().typed, practice=True)"),
    ("an unknown word stops the page", W, "return does[what]() if what in does else own.listing()", "return does[what]()"),
    # ---- what a place hands on
    ("an earlier yes covers what they typed", C, " and kept >= way.consent.typed)", ")"),
    ("what they typed is handed on with no yes", C, "                if self._covers_typed(way, one):\n                    allowed", "                if True:\n                    allowed"),
    ("what they typed is listed with no yes", C, "covered = bool(one and place.typed and self._covers_typed(place.way(one.get(\"way\")), one))", "covered = bool(one and place.typed)"),
    ("a sign-in that comes to nothing leaves it on", C, "            self._let_typed()  # what an earlier yes covers, and no more", "            pass"),
    ("a sheet agreed to again changes nothing", C, "        elif signing[\"terms\"]:  # the sheet", "        elif False:  # the sheet"),
    ("the first reading comes without what they typed", C, "            self._own.let_typed(True)  # the sheet just agreed to says so", "            pass  # the sheet just agreed to says so"),
    ("the offer is made on Home", CANVAS, "TYPED_TOO = dict(terms=2, typed=2, quiet=True,", "TYPED_TOO = dict(terms=2, typed=2, quiet=False,"),
    ("any yes covers what they typed", CANVAS, "TYPED_TOO = dict(terms=2, typed=2,", "TYPED_TOO = dict(terms=2, typed=1,"),
    ("a quiz's answers are listed", WHOLE, " or one.get(\"quiz\") is True or course.get(\"skipped\"):", " or course.get(\"skipped\"):"),
    ("the shortest of what they posted is taken", WHOLE, "\"text\": max(texts, key=len)", "\"text\": min(texts, key=len)"),
    ("the oldest comes first", WHOLE, "key=lambda one: one[\"when\"], reverse=True)\n\n\ndef listed", "key=lambda one: one[\"when\"])\n\n\ndef listed"),
    ("Noir's own browser hands it on unasked", OWN, " if typed and _typed(handed) else {})}", " if _typed(handed) else {})}"),
    ("Noir's own browser hands on others' posts", OWN, " and _ident(one.get(\"user_id\")) == mine][:MOST_POSTS]", "][:MOST_POSTS]"),
    ("the helper hands it on unasked", BACK, "handed && orders.typed ? typedOf", "handed ? typedOf"),
    ("the helper hands on others' posts", BACK, " && ident(one.user_id) === mine)", ")"),
    ("the helper is never told", HOST, "**({\"typed\": True} if asked.get(\"typed\") is True else {})}", "}"),
    ("asking for a file takes the yes back", HELP, ", **({\"typed\": True} if asked.get(\"typed\") is True else {})})", "})"),
    ("the yes taken back stays with the helper", HELP, "        asked.pop(\"typed\", None)\n", "        on = on or asked.get(\"typed\") is True\n"),
    # ---- the pages
    ("something is ticked for them", PAGE, "rows.push({ ...one, on: false });", "rows.push({ ...one, on: true });"),
    ("Use these can be pressed with nothing ticked", PAGE, "      use.disabled = !n;\n", ""),
    ("what Noir drafted is offered as theirs", PAGE, " || store.draftsOf({ id: one.id, title: one.title, course: one.course }).length) continue;", ") continue;"),
    ("where it goes isn't said", PAGE, "go to ${company()} with each post or essay Noir drafts.${twice}`", "go along.${twice}`"),
    ("the two calls aren't said before", PAGE, " First it drafts one thing twice, so you can say which sounds like you: 2 calls on ${plan()}.", ""),
    ("closing the sheet lets the drafts run on", PAGE, "closed: () => { open = false; if (waiting) side(\"stop\"); }", "closed: () => { open = false; }"),
    ("the second is chosen as the first", PAGE, "one(\"Second\", got.second, \"second\")", "one(\"Second\", got.second, \"first\")"),
    ("not used yet isn't said", PAGE, "        now.pieces.length && !now.on ? notUsed(now) : null,\n", ""),
    ("forgetting asks nothing first", PAGE, "    if (yes) act(\"forget\");", "    act(\"forget\");"),
    ("what was picked up is said under every part", PAGE, "one.at === `${versionId}/${at}`", "one.at"),
    ("a draft doesn't say what it followed", PAGE, "    if (!voice) return null;\n", "    return null;\n"),
    ("the question doesn't say what goes along", PAGE, "    if (!told || !told.use) return \"\";\n    const most", "    if (told) return \"\";\n    const most"),
    ("Settings says it goes by what isn't used", PAGE, "${off ? \"has\" : \"goes by\"}", "goes by"),
    ("a change is handed over again and again", PAGE, "sent.get(one.id) !== mark(one)", "true"),
    ("a place read again changes nothing on the sheet", CARDS, "    if (window.noir.writing) window.noir.writing.again();\n", ""),
    ("the page offers it on Home", CARDS, "(!everywhere && one.state.grew.quiet)", "false"),
    ("their own words are read as Noir's", STORE, "was.by === \"noir\" && part.by !== \"noir\"", "part.by !== \"noir\""),
    ("pasted text isn't said to be pasted", STORE, "...(pasted ? { pasted: true } : {})", ""),
    ("any task's note is a request", STORE, "run.note && run.sentBack && (task(run.task) || {}).draft", "run.note && run.sentBack"),
    ("a long paste goes unseen", COURSE, "> PASTED_WORDS) editing.pasted = true;", "> 9999) editing.pasted = true;"),
    ("a changed part is handed over at the next start only", COURSE, "done(); app().render(); writing().learn(); };", "done(); app().render(); };"),
    ("what is said under a part never shows", COURSE, "partRow(version, part, at, can), ...(can ? writing().picked(version.id, at) : [])", "partRow(version, part, at, can)"),
    ("a pressed notice stays on what is open", APP, "return route === \"coursework\" ? render() : go(\"coursework\");", "return go(\"coursework\");"),
]

if __name__ == "__main__":
    harness.main()
