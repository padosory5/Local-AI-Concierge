"""Faults planted one at a time in what was built on 24 December 2026 for drafts that are always asked for: what is worth a notice
and how it is said, staying by the clock, starting with Windows, "Draft it" on Home, and Settings' two lines. A fault no test
catches is a gap in the tests. The harness is the lectures build's: the repository itself is never changed.

    python evals/school/ask-first/planted_faults.py [log]     # from the repository's top"""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("harness", Path(__file__).parents[1] / "lectures" / "planted_faults.py")
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)

WEB = "concierge/ui/workspace/web/"
N, B, W, C = "concierge/notices.py", "concierge/ui/workspace/background.py", "concierge/ui/workspace/__init__.py", "concierge/connections/__init__.py"
STORE, COURSE, CARDS, PAGES, APP = WEB + "store.js", WEB + "coursework.js", WEB + "connections.js", WEB + "pages.js", WEB + "app.js"
ENGINE, DRAWN, DRAFTS = "tests/test_notices.py", "tests/test_workspace_ask_first.py", "tests/test_workspace_drafts.py"
harness.TESTS = {N: [ENGINE], B: [ENGINE], W: [ENGINE, "tests/test_workspace_due.py"], C: [ENGINE], STORE: [DRAWN], COURSE: [DRAWN, DRAFTS], CARDS: [DRAWN], PAGES: [DRAWN], APP: [DRAWN]}
harness.FAULTS = [
    # ---- what is worth a word
    ("anything new is told of, a survey too", N, "        kind = SORTS.get(item.get(\"sort\"))\n", "        kind = SORTS.get(item.get(\"sort\"), WORK)\n"),
    ("news goes back two days", N, "timedelta(days=1)  # the start", "timedelta(days=2)  # the start"),
    ("news begins this morning", N, "timedelta(days=1)  # the start", "timedelta(days=0)  # the start"),
    ("the start of yesterday itself is too old", N, "first and first >= since", "first and first > since"),
    ("what is handed in is told of", N, "item.get(\"state\") not in SETTLED and ", ""),
    ("excused work is told of", N, "SETTLED = (HANDED_IN, EXCUSED, DONE)", "SETTLED = (HANDED_IN, DONE)"),
    ("what the user ticked is told of", N, "not item.get(\"ticked\") and ", ""),
    ("graded work is told of as new", N, " and not item.get(\"graded\"):\n            posted", ":\n            posted"),
    ("what is hidden from Home is told of", N, " and not one.get(\"hidden\")]", "]"),
    ("grades of things with no date are left out", N, "*(one for one in due.get(\"undated\") or [] if isinstance(one, dict))", "*[]"),
    ("an old grade is told of", N, "seen and seen >= since", "seen"),
    ("a grade first seen now isn't enough to be graded", N, "if item.get(\"graded\") and seen", "if seen"),
    ("work comes in the order of its name", N, "key=lambda one: (one[\"due\"] or \"9\", one[\"title\"])", "key=lambda one: one[\"title\"]"),
    # ---- how it is said
    ("a grade is said to be posted work", N, "\"Grade posted: {}\" if one[\"kind\"] == GRADE else", "\"Grade posted: {}\" if False else"),
    ("a grade says when the work was due", N, "\"\" if one[\"kind\"] == GRADE else when(", "when("),
    ("a draft is offered for an exam", N, "if one[\"kind\"] == WORK else \"Open Noir to see it.\"", "if one[\"kind\"] != GRADE else \"Open Noir to see it.\""),
    ("a long name pushes out what happened", N, "        title = _titled(\"Grade posted: {}\" if one[\"kind\"] == GRADE else \"{} was posted\", one[\"title\"])", "        title = _cut((\"Grade posted: {}\" if one[\"kind\"] == GRADE else \"{} was posted\").format(one[\"title\"]), MAX_TITLE)"),
    ("the words can be longer than Windows shows", N, "_cut(f\"{_listed(named)}.\", MAX_TEXT)", "_cut(f\"{_listed(named)}.\", 9999)"),
    ("every thing is named however many", N, "for one in told[:MOST_NAMED]]", "for one in told]"),
    ("the ones not named aren't counted", N, "        named.append(f\"{len(told) - len(named)} more\")\n", "        pass\n"),
    ("several lead to the first", N, "MAX_TEXT), \"open\": \"\"}", "MAX_TEXT), \"open\": told[0][\"id\"]}"),
    ("one thing leads home", N, "\"open\": one[\"id\"]}", "\"open\": \"\"}"),
    ("a day with no time is given one", N, "return f\"due {named}\" if day else", "return f\"due {named}\" if False else"),
    ("tomorrow is a date", N, "{0: \"today\", 1: \"tomorrow\"}", "{0: \"today\"}"),
    ("a draft that stopped short is said to be waiting", N, "\"Incomplete\": (\"The draft of {} stopped early\"", "\"Incomplete\": (\"A first draft of {} is waiting\""),
    ("a finished draft doesn't say nothing was handed in", N, " Nothing was handed in.\")", "\")"),
    ("a draft's notice leads home", N, "\"open\": thing}", "\"open\": \"\"}"),
    # ---- a place that can't be read until the user sees to it
    ("a sign-in that ran out is said nowhere", N, "[*news(listing, now), *wants]", "news(listing, now)"),
    ("a place not connected is said to need a sign-in", N, "state.get(\"connected\") and (state", "(state"),
    ("a place that turned Noir away is said nowhere", N, "(state.get(\"out\") or state.get(\"stopped\"))", "state.get(\"out\")"),
    ("a place that turned Noir away is said to want a sign-in", N, "if needs[0][\"out\"] else", "if True else"),
    ("a sign-in that runs out again isn't said", N, " if not one.startswith(f\"{NEEDS}:\") or one in still]", "]"),
    ("a sign-in still out is said at every look", N, " if not one.startswith(f\"{NEEDS}:\") or one in still]", " if not one.startswith(f\"{NEEDS}:\")]"),
    ("beside other news it isn't said", N, "- len(more)) + more}", "- len(more))}"),
    ("beside long news it is cut off", N, "_cut(said[\"text\"], MAX_TEXT - len(more)) + more", "_cut(said[\"text\"] + more, MAX_TEXT)"),
    ("the window opens on yesterday's page", B, " if target else \"window.noir.app.render()\")", " if target else \"0\")"),
    ("a page still loading stops the window from opening", B, "        except Exception:\n            pass  # a page still loading", "        except KeyError:\n            pass  # a page still loading"),
    # ---- each once
    ("a thing is told of again and again", N, "if not said.intersection(one[\"known\"])]", "]"),
    ("what was told is forgotten at a restart", N, "            if self._path:\n", "            if False:\n"),
    ("a row put together with another place's is told of again", N, "(item.get(\"id\"), *merged)", "(item.get(\"id\"),)"),
    ("a thing whose id moved is told of again", N, " + [f\"{item.get('title', '')}@{stamp}\"]", ""),
    ("a grade counts as told when its work was", N, "[f\"{kind}:{one}\" for one in _known(item, stamp)]", "[f\"{one}\" for one in _known(item, stamp)]"),
    ("what was told grows without end", N, "][-MOST_TOLD:]", "]"),
    ("a file of nonsense stops Noir", N, "if isinstance(told, list) else []", "if True else []"),
    # ---- closing the window
    ("Windows shutting down is held up", B, "if self._leaving or not by_user or", "if self._leaving or"),
    ("quitting is held back", B, "if self._leaving or not by_user or", "if not by_user or"),
    ("it is asked with no school connected", B, " and self._worth():", ":"),
    ("it is asked at every close", B, "            self._asked = True\n", ""),
    ("it is asked again after a no", B, "if self.keep is None and not", "if not self.keep and not"),
    ("a page that can't ask holds the window open", B, "        if not asked:  # a page that can't ask must not hold the window open\n            self.leave()\n", ""),
    ("a page that fails to ask holds the window open", B, "        except Exception:\n            asked = False\n", "        except Exception:\n            asked = True\n"),
    ("kept, the window closes all the same", B, "            self._soon(self._window.hide)\n            return True\n", "            return False\n"),
    ("a yes leaves the window up", B, "        if keep and told[\"ok\"]:\n            self._soon(self._window.hide)\n        elif not keep:", "        if not keep:"),
    ("a no leaves Noir running", B, "        elif not keep:\n            self._soon(self.leave)\n", ""),
    ("nothing is by the clock once kept", B, "            self._icon()\n        return {\"ok\": True, **self.told()}", "        return {\"ok\": True, **self.told()}"),
    ("the icon stays after quitting", B, "        self._leaving = True\n        self._desk.no_icon()\n        if self._window is not None:", "        self._leaving = True\n        if self._window is not None:"),
    ("an icon is there unasked", B, "        if self.keep and not self._leaving:\n            self._desk.icon", "        if not self._leaving:\n            self._desk.icon"),
    ("the icon isn't there at the next start", B, "            self._desk.hold(window, self.closing)\n            self._icon()\n", "            self._desk.hold(window, self.closing)\n"),
    # ---- starting with Windows
    ("starting with Windows needs no staying by the clock", B, "                    if starts and self.keep:", "                    if starts:"),
    ("a no to the first leaves Windows starting Noir", B, "                        starts = False\n", ""),
    ("the starter file is left behind", B, "                        (self._folder / STARTER).unlink(missing_ok=True)\n", ""),
    ("Windows opens a console window with it", B, "'\"{quiet if quiet.exists() else python}\"", "'\"{python}\""),
    ("the starter opens a window", B, "sys.exit(main([\"{quiet}\"]))", "sys.exit(main([]))"),
    ("the starter runs from wherever Windows is", B, "os.chdir({root!r})\n", ""),
    ("the starter can't find Noir", B, "sys.path.insert(0, {root!r})\n", ""),
    ("what Windows refuses isn't said", B, "                return {\"ok\": False, **self.told(), \"why\": NOT_KEPT}", "                return {\"ok\": True, **self.told()}"),
    ("the notices' name is left behind", B, "                        self._desk.erase(rf\"{APP_KEY}\\{self._app_id}\", \"DisplayName\")\n", ""),
    # ---- notices
    ("notices are shown with nothing kept", B, "if not notice or not self.keep or self._leaving", "if not notice or self._leaving"),
    ("a notice is shown over the open window", B, "            if self._desk.in_front(self._window):\n                return\n", ""),
    ("what was on Home before it was kept is told of", B, "        self._say(notices.words(self._notices.fresh(listing, self._now()), self._now()))", "        if self.keep:\n            self._say(notices.words(self._notices.fresh(listing, self._now()), self._now()))"),
    ("a pressed notice only opens the window", B, "        self.open(self._open or HOME)", "        self.open()"),
    ("a notice about several leads to the last one's thing", B, "            self._open = notice[\"open\"]\n", "            self._open = notice[\"open\"] or self._open\n"),
    ("a notice Windows won't show stops the reading", B, "        except Exception:\n            pass  # a notice is never worth failing over", "        except KeyError:\n            pass  # a notice is never worth failing over"),
    ("another system is offered it", B, "        if not self._desk.here:\n            return {\"here\": False", "        if False:\n            return {\"here\": False"),
    ("the bell has the guard's own name", B, "f\"Local\\\\{name}.Bell\"", "f\"Local\\\\{name}\""),
    ("the bell is heard once", B, "            while kernel.WaitForSingleObject(self._handle, 0xFFFFFFFF) == 0:", "            if kernel.WaitForSingleObject(self._handle, 0xFFFFFFFF) == 0:"),
    # ---- the window's side
    ("a draft the user stopped is told of", W, "DRAFT_ENDS = (\"Finished\", \"Incomplete\", \"Failed\")", "DRAFT_ENDS = (\"Finished\", \"Incomplete\", \"Failed\", \"Stopped\")"),
    ("a draft that failed isn't told of", W, "DRAFT_ENDS = (\"Finished\", \"Incomplete\", \"Failed\")", "DRAFT_ENDS = (\"Finished\", \"Incomplete\")"),
    ("any run's end is told of as a draft's", W, "            if isinstance(draft, dict):\n                self", "            draft = draft or {}\n            if True:\n                self"),
    ("a reading asked for isn't looked at for news", W, "return self._news(self._places().check(str(key or \"\"), asked=bool(asked)))", "return self._places().check(str(key or \"\"), asked=bool(asked))"),
    ("a reading by itself isn't looked at for news", W, "        self._news(listing)\n\n    def _news", "\n    def _news"),
    ("a second start doesn't ring", W, "Doorbell(_named(folder)).ring():", "False:"),
    ("a second start with Windows brings the window up", W, "        if not args.quiet:\n", "        if True:\n"),
    ("started with Windows after it was switched off, Noir stays", W, "        if args.quiet and not bridge._background.keep:\n            return 0", "        if False:\n            return 0"),
    ("a reading that lands as Noir opens is missed", C, "            first = True  # how things", "            first = False  # how things"),
    # ---- Draft it, on Home
    ("a draft is offered for an exam on Home", COURSE, "item.sort !== \"hand_in\" || !item.course", "!item.course"),
    ("a draft is offered for what is handed in", COURSE, " || item.graded || due.settled(item)) return false;\n    if (store.draftsOf", " || item.graded) return false;\n    if (store.draftsOf"),
    ("a draft is offered where one is being written", COURSE, "    if (store.draftsOf(item).some((one) => one.status !== \"cancelled\" && (store.runOf(one.id) || reading.versions(one.id).length))) return false;\n", ""),
    ("pressed twice, two drafts are begun", COURSE, "    if (pressed.has(item.id)) return;\n", ""),
    ("a press can be made only once", COURSE, "    } finally { pressed.delete(item.id); }", "    } finally { /* */ }"),
    ("a Space is made unasked", COURSE, "        if (!(await confirm({ title: `Make a Space for", "        if (false && !(await confirm({ title: `Make a Space for"),
    ("with nobody to write it the press does nothing", COURSE, "      if (!who || !store.runsOn(who).plan) return toDraft(item);", "      if (!who || !store.runsOn(who).plan) return undefined;"),
    ("words hidden in the instructions are drafted past", COURSE, "      if (read && (read.hidden || []).length) {", "      if (false) {"),
    ("the engine's no is said nowhere", COURSE, "      else if (stuck[item.id]) toDraft(item);\n", ""),
    ("what it said once is said every time", COURSE, "if (ask && !store.draftedHere(space.id, who) && !(await", "if (ask && !(await"),
    ("nothing is ever said before a draft", COURSE, "if (ask && !store.draftedHere(space.id, who) && !(await", "if (false && !(await"),
    ("it isn't said that this is asked once", COURSE, ", `After this, Draft it starts at once in ${space.name}.`]", "]"),
    ("a yes for one model is a yes for any", STORE, " && run.plan && run.plan.key === who.model;", " && run.plan;"),
    ("a yes for one course is a yes for all", STORE, "return run.agent === who.id && run.space === spaceId && what", "return run.agent === who.id && what"),
    ("any task here counts as a draft", STORE, "&& what && what.draft && run.plan", "&& what && run.plan"),
    ("new work has no draft beside it", CARDS, "return draftable(item) ? el(\"div\", \"news-with\", row, draftIt(item)) : row; }", "return row; }"),
    ("a row on Home never has Draft it", CARDS, "over ? null : draftable(item) ? draftIt(item) : button(", "over ? null : button("),
    # ---- the question, Settings, and a pressed notice
    ("the question isn't told to have been asked", APP, "    });\n    return true;\n  }\n\n  function noticed", "    });\n    return false;\n  }\n\n  function noticed"),
    ("the two answers are swapped", APP, "run: () => answer(false) }", "run: () => answer(true) }"),
    ("the question names no school", APP, "names[0] || \"your school\"", "\"your school\""),
    ("a notice about several opens a thing", APP, "if (target && target !== \"home\")", "if (target)"),
    ("any run is said to be a draft", APP, "return what && what.draft && what.about ?", "return what ?"),
    ("Settings offers it where there is none", PAGES, "    if (!clock.here) return null;\n", ""),
    ("the second switch doesn't wait for the first", PAGES, "(on) => change(null, on), !clock.keep)", "(on) => change(null, on))"),
    ("what Windows refused isn't said", PAGES, "      if (told && !told.ok && told.why) toast(told.why);\n", ""),
    ("the first switch turns the second", PAGES, "(on) => change(on, null))", "(on) => change(null, on))"),
]

if __name__ == "__main__":
    harness.main()
