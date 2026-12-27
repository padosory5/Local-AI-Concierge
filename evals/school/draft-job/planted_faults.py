"""Faults planted one at a time in the draft job (22 December 2026): the engine's side (concierge/drafting.py and
its hooks in execution.py) and the window's (the store, the Assignments page, Workflow, the kept file), each run
against tests/test_drafting.py and tests/test_workspace_drafts.py. A fault no test catches is a gap in the tests.

    python evals/school/draft-job/planted_faults.py [log]        # from the repository's top; prints what was caught

Every file is put back as it was whatever happens, and checked to be."""
import hashlib, io, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
WEB = "concierge/ui/workspace/web/"
ENGINE = "concierge/drafting.py"
RUNS = "concierge/execution.py"
FAULTS = [
    # ---- the engine: stages, who may, choosing, gathering
    ("no stage says code did it", ENGINE, '**({"by": "code"} if key in BY_CODE else {})', ""),
    ("the choosing stage is told with no folder", ENGINE, "*([CHOOSE] if folders else [])", "CHOOSE"),
    ("an agent on this computer may draft", ENGINE, 'if not Plans.is_plan(agent.get("model")):', "if False:"),
    ("an agent that doesn't work on text may draft", ENGINE, 'if execution.TEXT not in (agent.get("capabilities") or []):', "if False:"),
    ("what the agent may not read passes", ENGINE, "        if not one.get(\"allowed\"):\n            return no(NO_ACCESS", "        if False:\n            return no(NO_ACCESS"),
    ("a folder that is gone passes", ENGINE, 'if kind == "folder" and not Path(where).is_dir():', "if False:"),
    ("a draft with no instructions passes", ENGINE, "    if not asks:\n        return no(NOTHING_ASKED)", ""),
    ("any number names a lecture", ENGINE, 'if int(number) in {int(one) for one in re.findall(r"\\d+", listed)}:', "if listed:"),
    ("a whole title is not a name", ENGINE, "    if len(words.split()) >= 2 and words in plain:\n        return True\n", ""),
    ("a file dated after it is due is taken", ENGINE, "elif until and day > until:", "elif False:"),
    ("a file from before its dates is taken", ENGINE, "elif since and day < since:", "elif False:"),
    ("an undated file is taken", ENGINE, '        elif not day:\n            one["left"] = "undated"\n', ""),
    ("the fallback takes three", ENGINE, 'reverse=True)[:2]:', 'reverse=True)[:3]:'),
    ("no fallback", ENGINE, "    if not any(one.get(\"why\") for one in out):", "    if False:"),
    ("named files do not come first", ENGINE, 'key=lambda one: (one["why"] != NAMED, ', "key=lambda one: (False, "),
    ("oldest first", ENGINE, '[-ord(letter) for letter in one.get("day") or ""]', '[ord(letter) for letter in one.get("day") or ""]'),
    ("no most files", ENGINE, "MOST_FILES = 6", "MOST_FILES = 60"),
    ("a file past the room is cut, not left", ENGINE, 'elif used + execution._tokens(whole) > has.given_tokens and (rests or taken or used + execution._tokens(whole[:2000]) > has.given_tokens):', "elif False:"),
    ("an instructions file with no words passes", ENGINE, "            if not whole:\n                raise execution._Cant(NO_WORDS.format(name=name))\n", ""),
    ("what was left is said in the result", ENGINE, "within=told, where=str(one[\"path\"]), quiet=True)", 'within=told, where=str(one["path"]))'),
    ("left for room is not kept", ENGINE, '            if one["left"] == "room":\n                left.append(one["name"])\n', ""),
    ("the collecting is not told", ENGINE, '        runtime._step(run, f"Collected {name}', '        (lambda *a, **k: None)(run, f"Collected {name}'),
    # ---- the one call
    ("the student's own parts are called the model's", ENGINE, '"the student\'s own" if part.get("by") in (YOURS, CHANGED) else "yours"', '"yours"'),
    ("what the student wants is not sent", ENGINE, '    if note:\n        pieces.append(("WHAT THE STUDENT WANTS CHANGED", note))\n', ""),
    ("the earlier draft is not sent", ENGINE, "    if note and before:\n        earlier =", "    if False:\n        earlier ="),
    ("the course material is not sent", ENGINE, 'pieces += [(f"COURSE MATERIAL. {one[\'name\']}", one["text"]) for one in rests]', ""),
    ("an empty part is kept", ENGINE, 'if one["answer"] or one["needs"] or one["why"]:', "if True:"),
    ("unsure by anything truthy", ENGINE, 'part.get("unsure") is True', 'bool(part.get("unsure"))'),
    ("no most parts", ENGINE, "    return out[:MAX_PARTS]", "    return out"),
    ("the student's parts are not put back", ENGINE, "        if old.get(\"by\") not in (YOURS, CHANGED):\n            continue\n        theirs", "        if True:\n            continue\n        theirs"),
    ("a part the model dropped stays dropped", ENGINE, "            parts.insert(min(at, len(parts)), theirs)", "            pass"),
    ("put back, the part is called the model's", ENGINE, '"unsure": False, "why": "", "by": old["by"]}', '"unsure": False, "why": "", "by": NOIRS}'),
    ("sent back, the system note is the first one", ENGINE, 'HOW + (AGAIN if again else "")', "HOW"),
    ("the built-in model writes the draft", ENGINE, "filled = runtime._ask_form(run, messages, SCHEMA, answering=True)", "filled = runtime._ask_form(run, messages, SCHEMA)"),
    ("an empty draft is finished", ENGINE, "            raise execution._Cant(execution._by(NO_DRAFT, run.writer), execution.NOTHING_WRITTEN)", "            pass"),
    ("a draft cut off is finished", ENGINE, '        runtime._ran_out(run, "form", run.writer)', "        pass"),
    ("what went to the company lacks the files", ENGINE, '*[one["name"] for one in got["rests"]], ', ""),
    ("no room is not said", ENGINE, '    if got["left"]:\n        says.append', "    if False:\n        says.append"),
    ("the putting back is not told", ENGINE, "    if back:\n        runtime._step", "    if False:\n        runtime._step"),
    ("the model's own words hold code's line", ENGINE, 'run.answer = run.own = "\\n\\n".join(part["answer"] for part in parts if part["answer"])', 'run.answer = run.own = run.lead'),
    ("the draft is not on the run", ENGINE, '    run.draft = {"parts": parts,', '    _ = {"parts": parts,'),
    # ---- the draft as text
    ("the user's parts are not marked in the text", ENGINE, '(" (yours)" if part.get("by") in (YOURS, CHANGED) else "")', '""'),
    ("flags are not in the text", ENGINE, "        lines += [f\"Flagged: {flag['says']}\" for flag in draft.get(\"flags\") or [] if flag.get(\"part\") == part[\"part\"]]\n", ""),
    ("what is needed is not in the text", ENGINE, "        lines += [f\"Needs from you: {part['needs']}\"] if part.get(\"needs\") else []\n", ""),
    ("a label is always called a part", ENGINE, 'return f"Part {label}" if re.fullmatch(r"[\\divxlc]{1,6}[.)]?|[a-z][.)]?", str(label).strip(), re.I) else str(label).strip()', 'return f"Part {label}"'),
    # ---- code's checks
    ("a sum half off is rounding", ENGINE, "CLOSE = 0.005 ", "CLOSE = 0.5 "),
    ("every sum holds", ENGINE, '"written": stated.group(1) + stated.group(2), "holds": holds})', '"written": stated.group(1) + stated.group(2), "holds": True})'),
    ("a label is read as a number", ENGINE, "            if tight(at) and word(found[at - 1].group().strip()):", "            if False:"),
    ("a unit's slash divides", ENGINE, '            if not spaced and word(after) and before[0] == "unit":', "            if False:"),
    ("x never multiplies", ENGINE, 'elif token in ("x", "X") and number_next and before[0] in ("number", "percent", "unit", "paren"):', "elif False:"),
    ("of never multiplies", ENGINE, 'elif token.lower() == "of" and before[0] == "percent":', "elif False:"),
    ("a percent is a whole number", ENGINE, '_number(token) / 100 if token.endswith("%") else _number(token)', "_number(token)"),
    ("the student's own part is checked", ENGINE, "    for part in parts:\n        if part.get(\"by\") in (YOURS, CHANGED):\n            worked |=", "    for part in parts:\n        if False:\n            worked |="),
    ("a figure worked out is called not given", ENGINE, "if plain in derived or plain in worked or _held(number, basis, values):", "if _held(number, basis, values):"),
    ("a figure a sum starts from is excused by what the sum comes to", ENGINE, "if own.get(plain) not in operands and _comes_of(", "if _comes_of("),
    ("no figure is two others' doing", ENGINE, "if own.get(plain) not in operands and _comes_of(plain, [value for other, value in own.items() if other != plain]):", "if False:"),
    ("two others' doing, by half a percent", ENGINE, 'slack = 0.5 * 10 ** -(len(plain.split(".")[1]) if "." in plain else 0) + 1e-9', "slack = 0.2 * value"),
    ("no conversions", ENGINE, "for by in (1, *CONVERSIONS))", "for by in (1,))"),
    ("no figure is flagged", ENGINE, "        if loose:\n            flag(part[\"part\"], \"figure\"", "        if False:\n            flag(part[\"part\"], \"figure\""),
    ("a question's limit is held to the whole draft", ENGINE, "        one = by_number.get(int(names.group(1))) if names else None", "        one = None"),
    ("too short is fine", ENGINE, "if (low and words < low) or (high and words > high):", "if high and words > high:"),
    ("too long is fine", ENGINE, "if (low and words < low) or (high and words > high):", "if low and words < low:"),
    ("a question with no part is fine", ENGINE, "            if number not in by_number:\n", "            if False:\n"),
    ("order-like lines are not flagged", ENGINE, "        lines = suspicious(text)\n", "        lines = []\n"),
    ("no most flags", ENGINE, "    return flags[:MAX_FLAGS]", "    return flags"),
    # ---- the engine's hooks
    ("a draft is fitted as any task", RUNS, '    if brief.get("draft"):\n        return _drafting().fit(brief)\n', ""),
    ("a draft's stages are a text task's", RUNS, '        if run.brief.get("draft"):\n            return _drafting().stages(run.brief)\n', ""),
    ("the end does not carry the draft", RUNS, '            wrote["draft"] = run.draft', "            pass"),
    # ---- the store
    ("the engine is not told the dates", "store.js", 'draft: { since: what.draft.since || "", until: what.draft.until || "",', 'draft: { since: "", until: "",'),
    ("sent back, the draft as it stood is not sent", "store.js", "...(back && back.draft ? { before:", "...(false ? { before:"),
    ("sent back, whose each part is isn't said", "store.js", "({ part: part.part, answer: part.answer, by: part.by })", "({ part: part.part, answer: part.answer })"),
    ("the version does not keep the draft", "store.js", "        ...(event.draft ? { draft: event.draft } : {}),", "        "),
    ("refused, what was given stays given", "store.js", "        if (tie) tie.resources = tie.resources.filter((id) => !mine.includes(id));", ""),
    ("refused, the task is left behind", "store.js", "        if (isNew) { state.assignments =", "        if (false) { state.assignments ="),
    ("the folders are not given", "store.js", '...resourcesIn(spaceId).filter((one) => one.kind === "folder")];', "];"),
    ("the agent is not given what it reads", "store.js", "if (tie && !tie.resources.includes(piece.id)) { tie.resources.push(piece.id); mine.push(piece.id); }", ""),
    ("nothing is attached to the draft", "store.js", "if (!state.attachments.some((each) => each.task === made.id && each.resource === piece.id)) insert(\"attachments\", { id: fresh(), resource: piece.id, task: made.id });", ""),
    ("a draft with no instructions starts", "store.js", '    if (!given.some((one) => one.kind !== "folder")) return { ok: false, why: NOTHING_TO_DRAFT_FROM };\n', ""),
    ("drafted again, a second task is made", "store.js", '    let made = draftsOf(thing).find((one) => one.space === spaceId && one.status !== "completed" && one.status !== "cancelled") || null;', "    let made = null;"),
    ("a draft goes to the first agent, plan or not", "store.js", "all.find((one) => isPlan(one.model) && !busy(one)) || all.find((one) => isPlan(one.model)) || ", ""),
    ("the agent asked for is passed over", "store.js", "return all.find((one) => one.id === agentId) || ", "return "),
    ("the task is not about the thing", "store.js", "brief: `A first draft of ${thing.title}${thing.course ? `, for ${thing.course}` : \"\"}.`, about: thing });", "brief: `A first draft of ${thing.title}${thing.course ? `, for ${thing.course}` : \"\"}.` });"),
    ("Noir's version still waits beside the user's", "store.js", '      one.state = "earlier";\n      mine = insert("artifacts"', '      mine = insert("artifacts"'),
    ("an earlier version can be changed", "store.js", "|| inReview(one.task) !== one) return", ") return"),
    ("an empty part is kept", "store.js", '    if (!words) return { ok: false, why: "Write the part first. To drop it, tell Noir what to change." };\n', ""),
    ("the flags of a changed part stay", "store.js", "    mine.draft.flags = mine.draft.flags.filter((flag) => flag.part !== part.part);\n", ""),
    ("Noir's version is written over", "store.js", "    if (!one.edited) {\n      one.state", "    if (false) {\n      one.state"),
    ("a changed part is still Noir's", "store.js", 'by: part.by === "you" ? "you" : "changed", ', ""),
    ("Noir's version shares its parts with the user's", "store.js", "parts: one.draft.parts.map((part) => ({ ...part })), flags:", "parts: one.draft.parts, flags:"),
    ("the changed draft's text is not written again", "store.js", "    mine.text = window.noir.giving ? window.noir.giving.draftText(mine.draft) : mine.answer;\n", ""),
    ("the changed draft's own words are not kept", "store.js", '    mine.answer = mine.draft.parts.map((each) => each.answer).filter(Boolean).join("\\n\\n");\n', ""),
    ("the user's version is not marked as theirs", "store.js", 'answer: "", from: one.id, edited: true,', 'answer: "", from: one.id,'),
    ("the user's version does not say what it came from", "store.js", 'answer: "", from: one.id, edited: true,', 'answer: "", edited: true,'),
    ("the user's version is credited to the agent", "store.js", 'agent: "", by: "You", run: "",', 'agent: one.agent, by: one.by, run: "",'),
    # ---- the kept file and the text
    ("the page marks no part as yours in the text", "giving.js", '${part.by === "you" || part.by === "changed" ? " (yours)" : ""}', ""),
    ("the page's text has no flags", "giving.js", "      for (const flag of flags) if (flag.part === part.part) lines.push(`Flagged: ${flag.says}`);\n", ""),
    ("a draft is kept under the task's name alone", "giving.js", "    if (task.draft) return `${task.title} - Draft`;\n", ""),
    ("a draft can't be kept as a file", "review.js", '(view.task.skill && view.task.skill.keeps === "file") || view.task.draft)', '(view.task.skill && view.task.skill.keeps === "file"))'),
    # ---- the Assignments page
    ("an exam is offered a draft", "coursework.js", '...(item.sort === "hand_in" ? drafting(item, space, told) : [])', "...drafting(item, space, told)"),
    ("the press asks nothing", "coursework.js", "if (ask && !(await confirm({ title: `Draft ${item.title}?`, text, yes: \"Draft it\" }))) return;", ""),
    ("the question doesn't say where it goes", "coursework.js", '      runs.plan ? `They go to ${runs.company || "the plan\'s company"}, where ${runs.name} writes the draft in one call${runs.through ? `, through ${runs.through}` : ""}.` : "",\n', ""),
    ("the question doesn't say nothing is handed in", "coursework.js", '      "Nothing is handed in. The draft waits here for you to check."].filter(Boolean).join(" ");', '      ""].filter(Boolean).join(" ");'),
    ("the question doesn't name the folders", "coursework.js", "${folders.length ? `, and ${names(folders)} to take course files from` : \"\"}", ""),
    ("the dates are not said", "coursework.js", "since ? `dated from ${since} to ${day}` : `dated up to ${day}`", "`dated up to ${day}`"),
    ("since is the thing's own day", "coursework.js", "return before.length ? before[before.length - 1] : \"\";", "return day;"),
    ("since is the oldest one's day", "coursework.js", "return before.length ? before[before.length - 1] : \"\";", "return before.length ? before[0] : \"\";"),
    ("since comes from another course", "coursework.js", "one.sort === item.sort && store.courseKey(one.course) === key)", "one.sort === item.sort)"),
    ("a refusal is not said", "coursework.js", '    if (!done.ok) stuck[item.id] = done.why || "The draft couldn\'t be started.";\n', ""),
    ("an agent on this computer is offered Draft it", "coursework.js", "    if (!runs.plan) {\n      return [head, el(\"p\", \"part-quiet\", `A draft is written by a model", "    if (false) {\n      return [head, el(\"p\", \"part-quiet\", `A draft is written by a model"),
    ("Draft it with nothing added", "coursework.js", '    if (!asked.length) return [head, el("p", "part-quiet", "A draft is written from what it asks. Add that above first.")];\n', ""),
    ("where it goes is not said before the press", "coursework.js", "go to ${runs.company || \"that company\"}. It waits here for you to check.`),", "are used. It waits here for you to check.`),"),
    ("a part's flags are not shown", "coursework.js", '      ...flags.map((flag) => el("p", "cw-flag", el("b", "", "To check: "), flag.says)),\n', ""),
    ("what a part needs is not shown", "coursework.js", '      !yours && part.needs ? el("p", "cw-need", el("b", "", "Needs from you: "), part.needs) : null,\n', ""),
    ("why it is unsure is not shown", "coursework.js", '      !yours && part.unsure && part.why ? el("p", "cw-need", el("b", "", "Unsure: "), part.why) : null,\n', ""),
    ("unsure reads as sure", "coursework.js", 'part.unsure ? el("span", "cw-sure unsure", "Unsure") : el("span", "cw-sure", icon("check", 12), "Sure")', 'el("span", "cw-sure", icon("check", 12), "Sure")'),
    ("the user's part reads as Noir's", "coursework.js", 'const yours = part.by === "you" || part.by === "changed";', "const yours = false;"),
    ("a part to look at is not marked", "coursework.js", '${(!yours && (part.unsure || part.needs)) || flags.length ? " look" : ""}', ""),
    ("the box loses what is typed", "coursework.js", '      box.addEventListener("input", () => { editing.text = box.value; });\n', ""),
    ("the box opens empty", "coursework.js", "Object.assign(editing, { version: version.id, at, text: part.answer });", 'Object.assign(editing, { version: version.id, at, text: "" });'),
    ("every part opens for rewriting", "coursework.js", "if (editing.version === version.id && editing.at === at) {", "if (editing.version === version.id) {"),
    ("Cancel keeps the words", "coursework.js", 'button("btn small", "Cancel", () => { done(); app().render(); })', 'button("btn small", "Cancel", () => { store.editPart(version.id, at, editing.text); done(); app().render(); })'),
    ("an earlier version offers Rewrite", "coursework.js", "const can = Boolean(waits) && version === waits;", "const can = true;"),
    ("the draft's note is not shown", "coursework.js", '      draft.note ? el("p", "cw-note", draft.note) : null,\n', ""),
    ("what it was written from is not said", "coursework.js", '      el("p", "part-quiet", from + left),\n', ""),
    ("the user's version is said to be the agent's", "coursework.js", "const whose = version.edited ? `you changed version ${shown.from || shown.number - 1}` : `written by ${version.by}`;", "const whose = `written by ${version.by}`;"),
    ("loose flags are not shown", "coursework.js", '      loose.length ? el("div", "cw-loose", el("b", "", "To look at"), ...loose.map((flag) => el("p", "cw-flag", flag.says))) : null,\n', ""),
    ("an empty change is sent", "coursework.js", "          if (!words) return box.focus();\n", ""),
    ("the change is sent without its words", "coursework.js", "const sent = await store.sendBack(task.id, words);", 'const sent = await store.sendBack(task.id, "");'),
    ("checked it sends it back", "coursework.js", "() => { const said = store.approve(task.id); if (!said.ok) toast(said.why); }", '() => { store.sendBack(task.id, "again"); }'),
    ("an unfinished draft can be checked off", "coursework.js", '      if (version.state === "incomplete") {', "      if (false) {"),
    ("drafted again asks again and sends the old one", "coursework.js", 'button("btn small", "Draft it again", () => startDraft(item, space, told, false))', 'button("btn small", "Draft it again", () => store.sendBack(task.id, "again"))'),
    ("a failed try is not said", "coursework.js", '      ? el("p", "part-quiet bad", last.state === "failed" ? `The last try failed: ${last.error}` : "The last try was stopped.") : null;', "      ? null : null;"),
    ("why an unfinished draft stopped is not said", "coursework.js", 'rows.push(el("p", "part-quiet bad", version.why || "This draft stopped before it was whole."), tried,', "rows.push(tried,"),
    ("while it runs the draft offers a press", "coursework.js", "    if (run) {\n      // Being written now", "    if (false) {\n      // Being written now"),
    ("a checked draft can still be changed", "coursework.js", '      } else if (version.state === "approved") {\n        rows.push(el("p", "part-quiet", "You checked this draft. It is kept here, and handing it in is yours to do."));', '      } else if (version.state === "approved") {\n        rows.push(el("div", "cw-change", button("btn small", "Send", () => {})));'),
    ("a cancelled draft is shown", "coursework.js", 'const task = store.draftsOf(item).find((one) => one.space === space.id && one.status !== "cancelled") || null;', "const task = store.draftsOf(item)[0] || null;"),
    ("a draft is shown once more as a task under its instructions", "coursework.js", "filter((task) => task.space === space.id && !task.draft);", "filter((task) => task.space === space.id);"),
    # ---- Workflow
    ("Workflow doesn't say which steps code did", "reading.js", "at: row.at, lines: row.lines, kids: [], line: \"\", planned: row.planned, by: row.by || \"\" };", 'at: row.at, lines: row.lines, kids: [], line: "", planned: row.planned, by: "" };'),
    ("every step is said to be code's", "ops.js", 'node.by === "code" ? el("div", "node-by"', 'true ? el("div", "node-by"'),
    ("no step is said to be code's", "ops.js", 'node.by === "code" ? el("div", "node-by"', 'false ? el("div", "node-by"'),
    ("a part the user rewrote reads as sent back", "reading.js", 'else if (held === "earlier" && yours(result)) {', "else if (false) {"),
    ("the user's version leaves In hand", "ops.js", "const waits = result && (reading.yours(result) || result);", "const waits = result;"),
    ("the user's version's review is never done", "reading.js", 'else if (where === "approved") Object.assign(review, { status: "done", line: "Approved", version: mine.id });', ""),
    ("sent back from the user's version loses its note", "reading.js", "line: own && own.sentBack ? `Sent back: ${own.sentBack}` : \"Sent back\" });", 'line: "Sent back" });'),
]
TESTS = ["tests/test_drafting.py", "tests/test_workspace_drafts.py"]
env = dict(os.environ, LOCALAPPDATA=os.environ.get("LOCALAPPDATA", ""), PYTHONIOENCODING="utf-8")
place = lambda name: name if "/" in name else WEB + name
names = sorted({place(name) for _, name, _, _ in FAULTS})
kept = {name: io.open(name, encoding="utf-8", newline="").read() for name in names}
digest = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()
caught, missed, bad, lines = 0, [], [], []
try:
    for label, name, old, new in FAULTS:
        name = place(name)
        text = kept[name]
        unix = text.replace("\r\n", "\n")
        if unix.count(old) != 1:
            bad.append((label, unix.count(old)))
            continue
        planted = unix.replace(old, new)
        io.open(name, "w", encoding="utf-8", newline="").write(planted.replace("\n", "\r\n") if "\r\n" in text else planted)
        try:
            done = subprocess.run([sys.executable, "-m", "pytest", *TESTS, "-p", "no:cacheprovider", "-q", "-x"], capture_output=True, text=True, encoding="utf-8", env=env)
        finally:
            io.open(name, "w", encoding="utf-8", newline="").write(text)
        if done.returncode != 0:
            caught += 1
            lines.append(f"caught  {label}")
        else:
            missed.append(label)
            lines.append(f"MISSED  {label}")
        print(lines[-1], flush=True)
finally:
    for name, text in kept.items():
        io.open(name, "w", encoding="utf-8", newline="").write(text)
    same = all(digest(io.open(name, encoding="utf-8", newline="").read()) == digest(text) for name, text in kept.items())
tail = [f"{caught} of {len(FAULTS) - len(bad)} caught", f"missed: {missed}", f"not planted (the line isn't there once): {bad}", f"every file as it was: {same}"]
print("\n".join(tail))
if len(sys.argv) > 1:
    io.open(sys.argv[1], "w", encoding="utf-8").write("\n".join(lines + tail) + "\n")
